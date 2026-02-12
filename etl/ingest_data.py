import pandas as pd
from database.connection import get_db, engine
from sqlalchemy import text

def load_data():
    print("Loading data from CSVs...")
    
    # Read CSVs
    try:
        movies_df = pd.read_csv('data/movies.csv')
        ratings_df = pd.read_csv('data/ratings.csv')
    except FileNotFoundError:
        print("Error: CSV files not found in data/ directory.")
        return

    print(f"Loaded {len(movies_df)} movies and {len(ratings_df)} ratings.")

    # 1. Load Users
    print("Loading Users...")
    unique_users = ratings_df['userId'].unique()
    users_df = pd.DataFrame({'user_id': unique_users})
    
    # Use to_sql
    users_df.to_sql('users', engine, if_exists='append', index=False, method='multi', chunksize=1000)
    print("Users loaded.")

    # 2. Load Movies
    print("Loading Movies...")
    # Rename columns to match DB schema
    movies_df = movies_df.rename(columns={'movieId': 'movie_id', 'title': 'title', 'genres': 'genres'})
    movies_df.to_sql('movies', engine, if_exists='append', index=False, method='multi', chunksize=1000)
    print("Movies loaded.")

    # 3. Load Ratings
    print("Loading Ratings...")
    ratings_df = ratings_df.rename(columns={'userId': 'user_id', 'movieId': 'movie_id', 'rating': 'rating', 'timestamp': 'timestamp'})
    ratings_df.to_sql('ratings', engine, if_exists='append', index=False, method='multi', chunksize=1000)
    print("Ratings loaded.")

    print("ETL Process Complete!")

def clean_db():
    print("Cleaning existing data...")
    with engine.connect() as conn:
        conn.execute(text("TRUNCATE TABLE ratings CASCADE;"))
        conn.execute(text("TRUNCATE TABLE movies CASCADE;"))
        conn.execute(text("TRUNCATE TABLE users CASCADE;"))
        conn.commit()
    print("Database cleaned.")

if __name__ == "__main__":
    # Optional: Clean DB before loading to avoid duplicates if re-running
    clean_db()
    load_data()
