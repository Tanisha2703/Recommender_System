import joblib
import pandas as pd
import numpy as np
from database.connection import engine
from sqlalchemy import text

def get_recommendations(user_id, model_path='models/svd_model.pkl', n_recommendations=5):
    print(f"Loading model from {model_path}...")
    model_data = joblib.load(model_path)
    svd = model_data['svd_model']
    user_id_index = model_data['user_id_index']
    movie_id_columns = model_data['movie_id_columns']
    matrix_reduced = model_data['matrix_reduced']
    
    # Check if user exists in training data
    if user_id not in user_id_index:
        print(f"User {user_id} not found in training data.")
        return []
    
    # Get user index
    user_idx = user_id_index.get_loc(user_id)
    
    # Get user latent factors
    user_factors = matrix_reduced[user_idx].reshape(1, -1)
    
    # Predict ratings for all movies: User Factors * Component Matrix
    predicted_ratings = np.dot(user_factors, svd.components_)
    
    # Create Series
    predicted_ratings_series = pd.Series(predicted_ratings[0], index=movie_id_columns)
    
    # Get top N
    top_recommendations = predicted_ratings_series.sort_values(ascending=False).head(n_recommendations)
    
    # Get Movie Titles
    recommender_list = []
    print(f"\nTop {n_recommendations} Recommendations for User {user_id}:")
    with engine.connect() as conn:
        for movie_id, score in top_recommendations.items():
            query = text(f"SELECT title FROM movies WHERE movie_id = {movie_id}")
            result = conn.execute(query).fetchone()
            title = result[0] if result else "Unknown Title"
            print(f"- {title} (Score: {score:.2f})")
            recommender_list.append((title, score))
            
    return recommender_list

if __name__ == "__main__":
    # Test with a user ID from the dataset (e.g., 1)
    get_recommendations(user_id=1)
