import pandas as pd
import numpy as np
from sklearn.decomposition import TruncatedSVD
import joblib
from database.connection import engine
import os

def train_model():
    print("Loading data from database...")
    query = "SELECT user_id, movie_id, rating FROM ratings"
    df = pd.read_sql(query, engine)
    
    print(f"Loaded {len(df)} ratings.")
    
    # Create User-Item Matrix
    # Use pivot_table (can be memory intensive for huge datasets, but fine for 100k)
    print("Creating User-Item Matrix...")
    user_movie_matrix = df.pivot(index='user_id', columns='movie_id', values='rating').fillna(0)
    
    # Transpose for Item-based filtering concept (optional, but SVD usually on Users x Items)
    X = user_movie_matrix.values
    
    # Train SVD
    # n_components: latent factors
    n_components = 20
    print(f"Training SVD model with {n_components} components...")
    svd = TruncatedSVD(n_components=n_components, random_state=42)
    matrix_reduced = svd.fit_transform(X) # User latent factors
    
    # We need to save:
    # 1. The SVD model (components_) to reconstruct or find similarities
    # 2. The user_movie_matrix columns (to map back to movie_ids)
    # 3. The user_movie_matrix index (to map back to user_ids)
    
    model_data = {
        'svd_model': svd,
        'user_id_index': user_movie_matrix.index,
        'movie_id_columns': user_movie_matrix.columns,
        'matrix_reduced': matrix_reduced
    }
    
    targe_path = 'models/svd_model.pkl'
    joblib.dump(model_data, targe_path)
    print(f"Model saved to {targe_path}")
    
    # Calculate Explained Variance as a proxy for 'accuracy' (reconstruction quality)
    print(f"Explained Variance Ratio: {svd.explained_variance_ratio_.sum():.4f}")

if __name__ == "__main__":
    os.makedirs('models', exist_ok=True)
    train_model()
