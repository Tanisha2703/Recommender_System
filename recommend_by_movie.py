import joblib
import pandas as pd
import numpy as np
from database.connection import engine
from sqlalchemy import text
import difflib
import sys

def load_data():
    """Loads the model and fetches movie titles from the database."""
    print("Loading model and data...")
    # Load Model
    model_path = 'models/svd_model.pkl'
    try:
        model_data = joblib.load(model_path)
    except FileNotFoundError:
        print(f"Error: Model file not found at {model_path}. Please train the model first.")
        sys.exit(1)

    svd = model_data['svd_model']
    # user_id_index = model_data['user_id_index'] # Not needed for item-item
    movie_id_columns = model_data['movie_id_columns'] # List of movie_ids corresponding to columns
    # matrix_reduced = model_data['matrix_reduced'] # User factors, not needed

    # Fetch Movies from DB for Title Mapping
    try:
        with engine.connect() as conn:
            result = conn.execute(text("SELECT movie_id, title FROM movies")).fetchall()
            movies_df = pd.DataFrame(result, columns=['movie_id', 'title'])
    except Exception as e:
        print(f"Error connecting to database: {e}")
        sys.exit(1)

    return svd, movie_id_columns, movies_df

def get_movie_id_by_title(title, movies_df):
    """Finds the closest matching movie ID for a given title."""
    titles = movies_df['title'].tolist()
    matches = difflib.get_close_matches(title, titles, n=1, cutoff=0.4)
    
    if not matches:
        return None, None
    
    best_match = matches[0]
    movie_id = movies_df[movies_df['title'] == best_match]['movie_id'].values[0]
    return movie_id, best_match

def recommend_similar_movies(input_movie_title, top_k=5):
    svd, movie_id_columns, movies_df = load_data()
    
    # movie_id_columns is a list/index where position i corresponds to the i-th column in svd.components_
    # We need to map movie_id -> column index
    movie_id_to_col_idx = {mid: i for i, mid in enumerate(movie_id_columns)}

    # Find the movie
    input_movie_id, matched_title = get_movie_id_by_title(input_movie_title, movies_df)
    
    if input_movie_id is None:
        print(f"Movie '{input_movie_title}' not found.")
        return

    print(f"found match : '{matched_title}' (ID: {input_movie_id})")

    if input_movie_id not in movie_id_to_col_idx:
        print(f"Movie '{matched_title}' was not part of the training data (not popular enough maybe?).")
        return

    col_idx = movie_id_to_col_idx[input_movie_id]

    # Get the feature vector for the input movie
    # svd.components_ shape is (n_components, n_items)
    movie_vector = svd.components_[:, col_idx]

    # Compute Cosine Similarity with all other movies
    # We can do this efficiently using matrix multiplication
    # Sim(A, B) = dot(A, B) / (norm(A) * norm(B))
    
    # 1. Compute norms of all movie vectors
    # axis=0 because we want norm of each column
    norms = np.linalg.norm(svd.components_, axis=0) 
    
    # Avoid division by zero
    norms[norms == 0] = 1e-10

    # 2. Compute dot products of input movie with all other movies
    # movie_vector is (n_components,), svd.components_ is (n_components, n_items)
    # result is (n_items,)
    dot_products = np.dot(movie_vector, svd.components_)

    # 3. Calculate similarities
    input_norm = np.linalg.norm(movie_vector)
    similarities = dot_products / (input_norm * norms)

    # 4. Get top K indices
    # argsort sorts in ascending order, so we take the last K+1 (including itself) and reverse
    # We want to skip the movie itself
    top_indices = np.argsort(similarities)[-(top_k+1):][::-1]
    
    print(f"\nMovies similar to '{matched_title}':")
    print("-" * 40)
    
    found_count = 0
    for idx in top_indices:
        if found_count >= top_k:
            break
            
        target_movie_id = movie_id_columns[idx]
        
        # Skip the input movie itself
        if target_movie_id == input_movie_id:
            continue
            
        # Get title
        target_title = movies_df[movies_df['movie_id'] == target_movie_id]['title'].values
        if len(target_title) > 0:
            print(f"{target_title[0]} (Similarity: {similarities[idx]:.4f})")
            found_count += 1
        else:
            # Fallback if title not in DB but ID in model
            print(f"Movie ID {target_movie_id} (Similarity: {similarities[idx]:.4f}) - Title Unknown")

if __name__ == "__main__":
    if len(sys.argv) > 1:
        movie_query = " ".join(sys.argv[1:])
    else:
        movie_query = input("Enter a movie title: ")
    
    recommend_similar_movies(movie_query)
