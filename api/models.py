"""
Pydantic models for API request/response validation.
"""
from pydantic import BaseModel, Field, validator
from typing import List, Optional
from datetime import datetime


class RecommendationRequest(BaseModel):
    """Request model for recommendations."""
    user_id: int = Field(..., gt=0, description="User ID")
    top_k: int = Field(default=10, ge=1, le=100, description="Number of recommendations")
    exclude_rated: bool = Field(default=True, description="Exclude already rated movies")


class MovieRecommendation(BaseModel):
    """Single movie recommendation."""
    movie_id: int
    title: str
    score: float = Field(..., description="Predicted rating score")
    genres: Optional[str] = None


class RecommendationResponse(BaseModel):
    """Response model for recommendations."""
    user_id: int
    recommendations: List[MovieRecommendation]
    count: int
    generated_at: datetime = Field(default_factory=datetime.now)


class HealthResponse(BaseModel):
    """Health check response."""
    status: str
    timestamp: datetime = Field(default_factory=datetime.now)
    database: bool
    model_loaded: bool
    version: str


class AnalyticsResponse(BaseModel):
    """Analytics summary response."""
    total_users: int
    total_movies: int
    total_ratings: int
    avg_rating: float
    avg_ratings_per_user: float
    avg_ratings_per_movie: float


class ModelMetadataResponse(BaseModel):
    """Model metadata response."""
    n_components: int
    n_users: int
    n_movies: int
    n_train_ratings: int
    n_test_ratings: int
    explained_variance_ratio: float
    rmse: float
    mae: float
    trained_at: str


class ErrorResponse(BaseModel):
    """Error response model."""
    error: str
    detail: Optional[str] = None
    timestamp: datetime = Field(default_factory=datetime.now)
