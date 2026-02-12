from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
import joblib
import pandas as pd
import numpy as np
import os
from database.connection import engine
from sqlalchemy import text

app = FastAPI(title="Movie Recommender API", version="1.0.0")

# Load Model
MODEL_PATH = 'models/svd_model.pkl'
if os.path.exists(MODEL_PATH):
    model_data = joblib.load(MODEL_PATH)
    svd = model_data['svd_model']
    user_id_index = model_data['user_id_index']
    movie_id_columns = model_data['movie_id_columns']
    matrix_reduced = model_data['matrix_reduced']
else:
    # Handle case where model isn't trained yet
    svd = None
    print("Warning: Model not found. Recommendations will fail.")

@app.get("/")
def read_root():
    return {"message": "Welcome to the Movie Recommender API"}

@app.get("/recommend/{user_id}")
def recommend(user_id: int, top_k: int = 5):
    """
    Get top K movie recommendations for a specific user.
    """
    if svd is None:
        raise HTTPException(status_code=503, detail="Model not loaded")
        
    if user_id not in user_id_index:
        raise HTTPException(status_code=404, detail="User not found in training data")
    
    # Get user index
    user_idx = user_id_index.get_loc(user_id)
    
    # Get user latent factors
    user_factors = matrix_reduced[user_idx].reshape(1, -1)
    
    # Predict ratings
    predicted_ratings = np.dot(user_factors, svd.components_)
    
    # Create Series
    predicted_ratings_series = pd.Series(predicted_ratings[0], index=movie_id_columns)
    
    # Get top K
    top_recommendations = predicted_ratings_series.sort_values(ascending=False).head(top_k)
    
    results = []
    
    # Fetch titles from DB
    movie_ids = top_recommendations.index.tolist()
    # Optimize: Fetch all titles in one query
    if movie_ids:
        movie_ids_str = ",".join(map(str, movie_ids))
        query = text(f"SELECT movie_id, title FROM movies WHERE movie_id IN ({movie_ids_str})")
        
        with engine.connect() as conn:
            db_results = conn.execute(query).fetchall()
            title_map = {row[0]: row[1] for row in db_results}
            
        for movie_id in movie_ids:
            score = float(top_recommendations[movie_id])
            title = title_map.get(movie_id, "Unknown Title")
            results.append({"movie_id": int(movie_id), "title": title, "score": score})
            
    return {"user_id": user_id, "recommendations": results}

@app.get("/analytics/summary")
def get_analytics():
    """
    Get basic dashboard stats.
    """
    with engine.connect() as conn:
        users = conn.execute(text("SELECT COUNT(*) FROM users")).scalar()
        movies = conn.execute(text("SELECT COUNT(*) FROM movies")).scalar()
        ratings = conn.execute(text("SELECT COUNT(*) FROM ratings")).scalar()
        
    return {
        "total_users": users,
        "total_movies": movies,
        "total_ratings": ratings
    }

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
