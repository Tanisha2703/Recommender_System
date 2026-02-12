"""
ETL pipeline for ingesting MovieLens data into PostgreSQL.
Implements batch processing and error handling.
"""
import pandas as pd
import sys
from pathlib import Path

# Add parent directory to path
sys.path.append(str(Path(__file__).parent.parent))

from database.connection import engine, check_db_connection, get_db_context
from sqlalchemy import text
from config import get_settings
from utils.logger import setup_logging, get_logger
from utils.exceptions import DatabaseError

settings = get_settings()
setup_logging(level=settings.log_level, format_type=settings.log_format)
logger = get_logger("etl")


def clean_db():
    """Clean existing data from database."""
    logger.info("Cleaning existing data...")
    try:
        with engine.connect() as conn:
            conn.execute(text("TRUNCATE TABLE ratings CASCADE;"))
            conn.execute(text("TRUNCATE TABLE movies CASCADE;"))
            conn.execute(text("TRUNCATE TABLE users CASCADE;"))
            conn.commit()
        logger.info("Database cleaned successfully")
    except Exception as e:
        logger.error(f"Failed to clean database: {str(e)}")
        raise DatabaseError(f"Database cleaning failed: {str(e)}")


def load_data():
    """Load MovieLens data from CSV files into PostgreSQL."""
    try:
        # Check database connection
        if not check_db_connection():
            raise DatabaseError("Database connection failed")
        
        logger.info("Starting data ingestion...")
        
        # Read CSV files
        movies_path = Path("data/movies.csv")
        ratings_path = Path("data/ratings.csv")
        
        if not movies_path.exists() or not ratings_path.exists():
            raise FileNotFoundError(
                "CSV files not found. Please ensure data/movies.csv and data/ratings.csv exist."
            )
        
        logger.info("Reading CSV files...")
        movies_df = pd.read_csv(movies_path)
        ratings_df = pd.read_csv(ratings_path)
        
        logger.info(f"Loaded {len(movies_df)} movies and {len(ratings_df)} ratings from CSV")
        
        # Data validation
        logger.info("Validating data...")
        assert 'movieId' in movies_df.columns, "movies.csv missing 'movieId' column"
        assert 'title' in movies_df.columns, "movies.csv missing 'title' column"
        assert 'userId' in ratings_df.columns, "ratings.csv missing 'userId' column"
        assert 'movieId' in ratings_df.columns, "ratings.csv missing 'movieId' column"
        assert 'rating' in ratings_df.columns, "ratings.csv missing 'rating' column"
        
        # 1. Load Users
        logger.info("Loading users...")
        unique_users = ratings_df['userId'].unique()
        users_df = pd.DataFrame({'user_id': unique_users})
        
        users_df.to_sql(
            'users',
            engine,
            if_exists='append',
            index=False,
            method='multi',
            chunksize=1000
        )
        logger.info(f"✓ Loaded {len(users_df)} users")
        
        # 2. Load Movies
        logger.info("Loading movies...")
        movies_df = movies_df.rename(columns={
            'movieId': 'movie_id',
            'title': 'title',
            'genres': 'genres'
        })
        
        # Handle missing genres
        movies_df['genres'] = movies_df['genres'].fillna('(no genres listed)')
        
        movies_df[['movie_id', 'title', 'genres']].to_sql(
            'movies',
            engine,
            if_exists='append',
            index=False,
            method='multi',
            chunksize=1000
        )
        logger.info(f"✓ Loaded {len(movies_df)} movies")
        
        # 3. Load Ratings
        logger.info("Loading ratings...")
        ratings_df = ratings_df.rename(columns={
            'userId': 'user_id',
            'movieId': 'movie_id',
            'rating': 'rating',
            'timestamp': 'timestamp'
        })
        
        # Validate ratings are in valid range
        invalid_ratings = ratings_df[
            (ratings_df['rating'] < 0) | (ratings_df['rating'] > 5)
        ]
        if len(invalid_ratings) > 0:
            logger.warning(f"Found {len(invalid_ratings)} invalid ratings, filtering...")
            ratings_df = ratings_df[
                (ratings_df['rating'] >= 0) & (ratings_df['rating'] <= 5)
            ]
        
        ratings_df[['user_id', 'movie_id', 'rating', 'timestamp']].to_sql(
            'ratings',
            engine,
            if_exists='append',
            index=False,
            method='multi',
            chunksize=5000
        )
        logger.info(f"✓ Loaded {len(ratings_df)} ratings")
        
        # Summary statistics
        logger.info("\n" + "=" * 50)
        logger.info("Data Ingestion Summary:")
        logger.info(f"  Users: {len(users_df)}")
        logger.info(f"  Movies: {len(movies_df)}")
        logger.info(f"  Ratings: {len(ratings_df)}")
        logger.info(f"  Avg Rating: {ratings_df['rating'].mean():.2f}")
        logger.info(f"  Rating Range: {ratings_df['rating'].min():.1f} - {ratings_df['rating'].max():.1f}")
        logger.info("=" * 50)
        
        logger.info("ETL process completed successfully!")
        
    except FileNotFoundError as e:
        logger.error(str(e))
        raise
    except Exception as e:
        logger.error(f"ETL process failed: {str(e)}", exc_info=True)
        raise DatabaseError(f"Data loading failed: {str(e)}")


if __name__ == "__main__":
    try:
        # Optional: Clean DB before loading to avoid duplicates
        clean_db()
        load_data()
    except Exception as e:
        logger.error(f"ETL failed: {str(e)}")
        sys.exit(1)
