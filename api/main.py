"""
FastAPI application for movie recommender system.
Implements industry-standard API patterns with proper error handling,
logging, monitoring, and documentation.
"""
from fastapi import FastAPI, HTTPException, Depends, status
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from sqlalchemy import text
from sqlalchemy.orm import Session
from typing import List
import time

from config import get_settings
from utils.logger import setup_logging, get_logger
from utils.exceptions import (
    RecommenderException,
    ModelNotFoundError,
    UserNotFoundError,
    InvalidParameterError
)
from database.connection import get_db, check_db_connection, get_db_stats, engine
from api.dependencies import get_recommender, reload_model
from api.models import (
    RecommendationRequest,
    RecommendationResponse,
    MovieRecommendation,
    HealthResponse,
    AnalyticsResponse,
    ModelMetadataResponse,
    ErrorResponse
)
from api.new_models import SimilarMoviesRequest, AnalyticsStatsResponse
import difflib
from models.recommender import SVDRecommender

# Initialize settings and logging
settings = get_settings()
setup_logging(level=settings.log_level, format_type=settings.log_format)
logger = get_logger("api")

# Create FastAPI app
app = FastAPI(
    title=settings.app_name,
    version=settings.app_version,
    description="Production-grade movie recommender system using SVD collaborative filtering",
    docs_url=f"{settings.api_prefix}/docs",
    redoc_url=f"{settings.api_prefix}/redoc",
    openapi_url=f"{settings.api_prefix}/openapi.json"
)

# CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# Request timing middleware
@app.middleware("http")
async def add_process_time_header(request, call_next):
    """Add processing time to response headers."""
    start_time = time.time()
    response = await call_next(request)
    process_time = time.time() - start_time
    response.headers["X-Process-Time"] = str(process_time)
    logger.debug(f"{request.method} {request.url.path} - {process_time:.3f}s")
    return response


# Exception handlers
@app.exception_handler(RecommenderException)
async def recommender_exception_handler(request, exc: RecommenderException):
    """Handle custom recommender exceptions."""
    logger.error(f"Recommender error: {exc.message}", extra=exc.details)
    
    status_code = status.HTTP_500_INTERNAL_SERVER_ERROR
    if isinstance(exc, ModelNotFoundError):
        status_code = status.HTTP_503_SERVICE_UNAVAILABLE
    elif isinstance(exc, UserNotFoundError):
        status_code = status.HTTP_404_NOT_FOUND
    elif isinstance(exc, InvalidParameterError):
        status_code = status.HTTP_400_BAD_REQUEST
    
    return JSONResponse(
        status_code=status_code,
        content=ErrorResponse(error=exc.message, detail=str(exc.details)).dict()
    )


# Root endpoint
@app.get("/", tags=["General"])
def read_root():
    """Root endpoint with API information."""
    return {
        "name": settings.app_name,
        "version": settings.app_version,
        "status": "running",
        "docs": f"{settings.api_prefix}/docs"
    }


# Health check endpoint
@app.get(
    f"{settings.api_prefix}/health",
    response_model=HealthResponse,
    tags=["Health"]
)
def health_check():
    """
    Health check endpoint for monitoring and load balancers.
    Checks database connectivity and model availability.
    """
    db_healthy = check_db_connection()
    
    try:
        model = get_recommender()
        model_loaded = model is not None
    except:
        model_loaded = False
    
    health_status = "healthy" if (db_healthy and model_loaded) else "unhealthy"
    
    return HealthResponse(
        status=health_status,
        database=db_healthy,
        model_loaded=model_loaded,
        version=settings.app_version
    )


# Recommendations endpoint
@app.post(
    f"{settings.api_prefix}/recommendations",
    response_model=RecommendationResponse,
    tags=["Recommendations"]
)
def get_recommendations(
    request: RecommendationRequest,
    recommender: SVDRecommender = Depends(get_recommender),
    db: Session = Depends(get_db)
):
    """
    Get personalized movie recommendations for a user.
    
    - **user_id**: User ID to get recommendations for
    - **top_k**: Number of recommendations (1-100)
    - **exclude_rated**: Whether to exclude already rated movies
    """
    try:
        logger.info(f"Getting recommendations for user {request.user_id}")
        
        # Get user's rated movies if excluding
        rated_movies = []
        if request.exclude_rated:
            query = text("SELECT movie_id FROM ratings WHERE user_id = :user_id")
            result = db.execute(query, {"user_id": request.user_id})
            rated_movies = [row[0] for row in result]
        
        # Get recommendations
        recommendations = recommender.recommend(
            user_id=request.user_id,
            top_k=request.top_k,
            exclude_rated=request.exclude_rated,
            rated_movies=rated_movies
        )
        
        # Fetch movie details
        movie_ids = [movie_id for movie_id, _ in recommendations]
        if movie_ids:
            placeholders = ",".join([f":id{i}" for i in range(len(movie_ids))])
            query = text(f"SELECT movie_id, title, genres FROM movies WHERE movie_id IN ({placeholders})")
            params = {f"id{i}": movie_id for i, movie_id in enumerate(movie_ids)}
            result = db.execute(query, params)
            
            movie_details = {row[0]: {"title": row[1], "genres": row[2]} for row in result}
            
            movie_recommendations = [
                MovieRecommendation(
                    movie_id=movie_id,
                    title=movie_details.get(movie_id, {}).get("title", "Unknown"),
                    score=score,
                    genres=movie_details.get(movie_id, {}).get("genres")
                )
                for movie_id, score in recommendations
            ]
        else:
            movie_recommendations = []
        
        return RecommendationResponse(
            user_id=request.user_id,
            recommendations=movie_recommendations,
            count=len(movie_recommendations)
        )
        
    except UserNotFoundError as e:
        raise HTTPException(status_code=404, detail=str(e))
    except Exception as e:
        logger.error(f"Recommendation error: {str(e)}", exc_info=True)
        raise HTTPException(status_code=500, detail=f"Failed to generate recommendations: {str(e)}")


# Similar movies endpoint
@app.post(
    f"{settings.api_prefix}/recommendations/similar",
    response_model=List[MovieRecommendation],
    tags=["Recommendations"]
)
def get_similar_movies(
    request: SimilarMoviesRequest,
    recommender: SVDRecommender = Depends(get_recommender),
    db: Session = Depends(get_db)
):
    """
    Get similar movies based on content/latent features.
    Provide either movie_id or title.
    """
    try:
        movie_id = request.movie_id
        
        # If title provided, find movie_id
        if not movie_id and request.title:
            # Fetch all titles to fuzzy match
            result = db.execute(text("SELECT movie_id, title FROM movies")).fetchall()
            movies_map = {row[1]: row[0] for row in result}
            titles = list(movies_map.keys())
            
            matches = difflib.get_close_matches(request.title, titles, n=1, cutoff=0.4)
            if matches:
                movie_id = movies_map[matches[0]]
                
        if not movie_id:
             raise HTTPException(status_code=404, detail="Movie not found")

        recommendations = recommender.get_similar_movies(movie_id=movie_id, top_k=request.top_k)
        
        # Fetch details
        movie_ids = [mid for mid, _ in recommendations]
        if not movie_ids:
            return []
            
        placeholders = ",".join([f":id{i}" for i in range(len(movie_ids))])
        query = text(f"SELECT movie_id, title, genres FROM movies WHERE movie_id IN ({placeholders})")
        params = {f"id{i}": mid for i, mid in enumerate(movie_ids)}
        result = db.execute(query, params)
        
        movie_details = {row[0]: {"title": row[1], "genres": row[2]} for row in result}
        
        return [
            MovieRecommendation(
                movie_id=mid,
                title=movie_details.get(mid, {}).get("title", "Unknown"),
                score=score,
                genres=movie_details.get(mid, {}).get("genres")
            )
            for mid, score in recommendations
        ]
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Similar movies error: {str(e)}", exc_info=True)
        raise HTTPException(status_code=500, detail=f"Failed to get similar movies: {str(e)}")


# Legacy endpoint for backward compatibility
@app.get(
    f"{settings.api_prefix}/recommend/{{user_id}}",
    response_model=RecommendationResponse,
    tags=["Recommendations"],
    deprecated=True
)
def recommend_legacy(
    user_id: int,
    top_k: int = 10,
    recommender: SVDRecommender = Depends(get_recommender),
    db: Session = Depends(get_db)
):
    """Legacy recommendation endpoint (deprecated, use POST /recommendations)."""
    request = RecommendationRequest(user_id=user_id, top_k=top_k)
    return get_recommendations(request, recommender, db)


# Analytics endpoint
@app.get(
    f"{settings.api_prefix}/analytics/summary",
    response_model=AnalyticsResponse,
    tags=["Analytics"]
)
def get_analytics(db: Session = Depends(get_db)):
    """
    Get system analytics and statistics.
    Provides overview of users, movies, and ratings.
    """
    try:
        # Get counts
        users = db.execute(text("SELECT COUNT(*) FROM users")).scalar()
        movies = db.execute(text("SELECT COUNT(*) FROM movies")).scalar()
        ratings = db.execute(text("SELECT COUNT(*) FROM ratings")).scalar()
        
        # Get averages
        avg_rating = db.execute(text("SELECT AVG(rating) FROM ratings")).scalar() or 0.0
        avg_ratings_per_user = ratings / users if users > 0 else 0.0
        avg_ratings_per_movie = ratings / movies if movies > 0 else 0.0
        
        return AnalyticsResponse(
            total_users=users,
            total_movies=movies,
            total_ratings=ratings,
            avg_rating=float(avg_rating),
            avg_ratings_per_user=float(avg_ratings_per_user),
            avg_ratings_per_movie=float(avg_ratings_per_movie)
        )
    except Exception as e:
        logger.error(f"Analytics error: {str(e)}", exc_info=True)
        raise HTTPException(status_code=500, detail="Failed to fetch analytics")


@app.get(
    f"{settings.api_prefix}/analytics/stats",
    response_model=AnalyticsStatsResponse,
    tags=["Analytics"]
)
def get_analytics_stats(db: Session = Depends(get_db)):
    """
    Get detailed analytics for dashboard.
    """
    try:
        # Top rated movies
        top_movies = db.execute(text("SELECT * FROM vw_top_movies LIMIT 10")).fetchall()
        top_movies_list = [
            {
                "title": row.title,
                "rating_count": row.rating_count,
                "avg_rating": float(row.avg_rating)
            }
            for row in top_movies
        ]
        
        # Genre distribution (simple count from movies table for now as view is complex)
        # In a real app we'd parse the pipe-separated genres
        genres_query = db.execute(text("SELECT genres FROM movies")).fetchall()
        genre_counts = {}
        for row in genres_query:
            if row[0]:
                for genre in row[0].split('|'):
                    genre_counts[genre] = genre_counts.get(genre, 0) + 1
                    
        return AnalyticsStatsResponse(
            top_rated_movies=top_movies_list,
            genre_distribution=genre_counts
        )
    except Exception as e:
        logger.error(f"Analytics stats error: {str(e)}", exc_info=True)
        # If view doesn't exist, might fail. 
        raise HTTPException(status_code=500, detail=f"Failed to fetch stats: {str(e)}")
setup_logging(level=settings.log_level, format_type=settings.log_format)
logger = get_logger("api")

# Create FastAPI app
app = FastAPI(
    title=settings.app_name,
    version=settings.app_version,
    description="Production-grade movie recommender system using SVD collaborative filtering",
    docs_url=f"{settings.api_prefix}/docs",
    redoc_url=f"{settings.api_prefix}/redoc",
    openapi_url=f"{settings.api_prefix}/openapi.json"
)

# CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# Request timing middleware
@app.middleware("http")
async def add_process_time_header(request, call_next):
    """Add processing time to response headers."""
    start_time = time.time()
    response = await call_next(request)
    process_time = time.time() - start_time
    response.headers["X-Process-Time"] = str(process_time)
    logger.debug(f"{request.method} {request.url.path} - {process_time:.3f}s")
    return response


# Exception handlers
@app.exception_handler(RecommenderException)
async def recommender_exception_handler(request, exc: RecommenderException):
    """Handle custom recommender exceptions."""
    logger.error(f"Recommender error: {exc.message}", extra=exc.details)
    
    status_code = status.HTTP_500_INTERNAL_SERVER_ERROR
    if isinstance(exc, ModelNotFoundError):
        status_code = status.HTTP_503_SERVICE_UNAVAILABLE
    elif isinstance(exc, UserNotFoundError):
        status_code = status.HTTP_404_NOT_FOUND
    elif isinstance(exc, InvalidParameterError):
        status_code = status.HTTP_400_BAD_REQUEST
    
    return JSONResponse(
        status_code=status_code,
        content=ErrorResponse(error=exc.message, detail=str(exc.details)).dict()
    )


# Root endpoint
@app.get("/", tags=["General"])
def read_root():
    """Root endpoint with API information."""
    return {
        "name": settings.app_name,
        "version": settings.app_version,
        "status": "running",
        "docs": f"{settings.api_prefix}/docs"
    }


# Health check endpoint
@app.get(
    f"{settings.api_prefix}/health",
    response_model=HealthResponse,
    tags=["Health"]
)
def health_check():
    """
    Health check endpoint for monitoring and load balancers.
    Checks database connectivity and model availability.
    """
    db_healthy = check_db_connection()
    
    try:
        model = get_recommender()
        model_loaded = model is not None
    except:
        model_loaded = False
    
    health_status = "healthy" if (db_healthy and model_loaded) else "unhealthy"
    
    return HealthResponse(
        status=health_status,
        database=db_healthy,
        model_loaded=model_loaded,
        version=settings.app_version
    )


# Recommendations endpoint
@app.post(
    f"{settings.api_prefix}/recommendations",
    response_model=RecommendationResponse,
    tags=["Recommendations"]
)
def get_recommendations(
    request: RecommendationRequest,
    recommender: SVDRecommender = Depends(get_recommender),
    db: Session = Depends(get_db)
):
    """
    Get personalized movie recommendations for a user.
    
    - **user_id**: User ID to get recommendations for
    - **top_k**: Number of recommendations (1-100)
    - **exclude_rated**: Whether to exclude already rated movies
    """
    try:
        logger.info(f"Getting recommendations for user {request.user_id}")
        
        # Get user's rated movies if excluding
        rated_movies = []
        if request.exclude_rated:
            query = text("SELECT movie_id FROM ratings WHERE user_id = :user_id")
            result = db.execute(query, {"user_id": request.user_id})
            rated_movies = [row[0] for row in result]
        
        # Get recommendations
        recommendations = recommender.recommend(
            user_id=request.user_id,
            top_k=request.top_k,
            exclude_rated=request.exclude_rated,
            rated_movies=rated_movies
        )
        
        # Fetch movie details
        movie_ids = [movie_id for movie_id, _ in recommendations]
        if movie_ids:
            placeholders = ",".join([f":id{i}" for i in range(len(movie_ids))])
            query = text(f"SELECT movie_id, title, genres FROM movies WHERE movie_id IN ({placeholders})")
            params = {f"id{i}": movie_id for i, movie_id in enumerate(movie_ids)}
            result = db.execute(query, params)
            
            movie_details = {row[0]: {"title": row[1], "genres": row[2]} for row in result}
            
            movie_recommendations = [
                MovieRecommendation(
                    movie_id=movie_id,
                    title=movie_details.get(movie_id, {}).get("title", "Unknown"),
                    score=score,
                    genres=movie_details.get(movie_id, {}).get("genres")
                )
                for movie_id, score in recommendations
            ]
        else:
            movie_recommendations = []
        
        return RecommendationResponse(
            user_id=request.user_id,
            recommendations=movie_recommendations,
            count=len(movie_recommendations)
        )
        
    except UserNotFoundError as e:
        raise HTTPException(status_code=404, detail=str(e))
    except Exception as e:
        logger.error(f"Recommendation error: {str(e)}", exc_info=True)
        raise HTTPException(status_code=500, detail=f"Failed to generate recommendations: {str(e)}")


# Similar movies endpoint
@app.post(
    f"{settings.api_prefix}/recommendations/similar",
    response_model=List[MovieRecommendation],
    tags=["Recommendations"]
)
def get_similar_movies(
    request: SimilarMoviesRequest,
    recommender: SVDRecommender = Depends(get_recommender),
    db: Session = Depends(get_db)
):
    """
    Get similar movies based on content/latent features.
    Provide either movie_id or title.
    """
    try:
        movie_id = request.movie_id
        
        # If title provided, find movie_id
        if not movie_id and request.title:
            # Fetch all titles to fuzzy match
            result = db.execute(text("SELECT movie_id, title FROM movies")).fetchall()
            movies_map = {row[1]: row[0] for row in result}
            titles = list(movies_map.keys())
            
            matches = difflib.get_close_matches(request.title, titles, n=1, cutoff=0.4)
            if matches:
                movie_id = movies_map[matches[0]]
                
        if not movie_id:
             raise HTTPException(status_code=404, detail="Movie not found")

        recommendations = recommender.get_similar_movies(movie_id=movie_id, top_k=request.top_k)
        
        # Fetch details
        movie_ids = [mid for mid, _ in recommendations]
        if not movie_ids:
            return []
            
        placeholders = ",".join([f":id{i}" for i in range(len(movie_ids))])
        query = text(f"SELECT movie_id, title, genres FROM movies WHERE movie_id IN ({placeholders})")
        params = {f"id{i}": mid for i, mid in enumerate(movie_ids)}
        result = db.execute(query, params)
        
        movie_details = {row[0]: {"title": row[1], "genres": row[2]} for row in result}
        
        return [
            MovieRecommendation(
                movie_id=mid,
                title=movie_details.get(mid, {}).get("title", "Unknown"),
                score=score,
                genres=movie_details.get(mid, {}).get("genres")
            )
            for mid, score in recommendations
        ]
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Similar movies error: {str(e)}", exc_info=True)
        raise HTTPException(status_code=500, detail=f"Failed to get similar movies: {str(e)}")


# Legacy endpoint for backward compatibility
@app.get(
    f"{settings.api_prefix}/recommend/{{user_id}}",
    response_model=RecommendationResponse,
    tags=["Recommendations"],
    deprecated=True
)
def recommend_legacy(
    user_id: int,
    top_k: int = 10,
    recommender: SVDRecommender = Depends(get_recommender),
    db: Session = Depends(get_db)
):
    """Legacy recommendation endpoint (deprecated, use POST /recommendations)."""
    request = RecommendationRequest(user_id=user_id, top_k=top_k)
    return get_recommendations(request, recommender, db)


# Analytics endpoint
@app.get(
    f"{settings.api_prefix}/analytics/summary",
    response_model=AnalyticsResponse,
    tags=["Analytics"]
)
def get_analytics(db: Session = Depends(get_db)):
    """
    Get system analytics and statistics.
    Provides overview of users, movies, and ratings.
    """
    try:
        # Get counts
        users = db.execute(text("SELECT COUNT(*) FROM users")).scalar()
        movies = db.execute(text("SELECT COUNT(*) FROM movies")).scalar()
        ratings = db.execute(text("SELECT COUNT(*) FROM ratings")).scalar()
        
        # Get averages
        avg_rating = db.execute(text("SELECT AVG(rating) FROM ratings")).scalar() or 0.0
        avg_ratings_per_user = ratings / users if users > 0 else 0.0
        avg_ratings_per_movie = ratings / movies if movies > 0 else 0.0
        
        return AnalyticsResponse(
            total_users=users,
            total_movies=movies,
            total_ratings=ratings,
            avg_rating=float(avg_rating),
            avg_ratings_per_user=float(avg_ratings_per_user),
            avg_ratings_per_movie=float(avg_ratings_per_movie)
        )
    except Exception as e:
        logger.error(f"Analytics error: {str(e)}", exc_info=True)
        raise HTTPException(status_code=500, detail="Failed to fetch analytics")


@app.get(
    f"{settings.api_prefix}/analytics/stats",
    response_model=AnalyticsStatsResponse,
    tags=["Analytics"]
)
def get_analytics_stats(db: Session = Depends(get_db)):
    """
    Get detailed analytics for dashboard.
    """
    try:
        # Top rated movies
        top_movies = db.execute(text("SELECT * FROM vw_top_movies LIMIT 10")).fetchall()
        top_movies_list = [
            {
                "title": row.title,
                "rating_count": row.rating_count,
                "avg_rating": float(row.avg_rating)
            }
            for row in top_movies
        ]
        
        # Genre distribution (simple count from movies table for now as view is complex)
        # In a real app we'd parse the pipe-separated genres
        genres_query = db.execute(text("SELECT genres FROM movies")).fetchall()
        genre_counts = {}
        for row in genres_query:
            if row[0]:
                for genre in row[0].split('|'):
                    genre_counts[genre] = genre_counts.get(genre, 0) + 1
                    
        return AnalyticsStatsResponse(
            top_rated_movies=top_movies_list,
            genre_distribution=genre_counts
        )
    except Exception as e:
        logger.error(f"Analytics stats error: {str(e)}", exc_info=True)
        # If view doesn't exist, might fail. 
        raise HTTPException(status_code=500, detail=f"Failed to fetch stats: {str(e)}")


# Model metadata endpoint
@app.get(
    f"{settings.api_prefix}/model/metadata",
    response_model=ModelMetadataResponse,
    tags=["Model"]
)
def get_model_metadata(recommender: SVDRecommender = Depends(get_recommender)):
    """Get metadata about the trained model."""
    return ModelMetadataResponse(**recommender.metadata)


# Model reload endpoint
@app.post(
    f"{settings.api_prefix}/model/reload",
    tags=["Model"]
)
def reload_model_endpoint():
    """
    Reload the model from disk.
    Useful after retraining the model.
    """
    try:
        reload_model()
        return {"message": "Model will be reloaded on next request"}
    except Exception as e:
        logger.error(f"Model reload error: {str(e)}", exc_info=True)
        raise HTTPException(status_code=500, detail="Failed to reload model")


# Database stats endpoint
@app.get(
    f"{settings.api_prefix}/database/stats",
    tags=["Database"]
)
def get_database_stats():
    """Get database connection pool statistics."""
    return get_db_stats()


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(
        app,
        host=settings.api_host,
        port=settings.api_port,
        log_level=settings.log_level.lower()
    )
