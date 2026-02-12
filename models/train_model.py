"""
Model training script with comprehensive evaluation and logging.
Follows ML engineering best practices.
"""
import pandas as pd
import sys
from pathlib import Path

# Add parent directory to path
sys.path.append(str(Path(__file__).parent.parent))

from database.connection import engine, check_db_connection
from models.recommender import SVDRecommender
from config import get_settings
from utils.logger import setup_logging, get_logger

settings = get_settings()
setup_logging(level=settings.log_level, format_type=settings.log_format)
logger = get_logger("train")


def train_model():
    """Train the SVD recommender model."""
    try:
        # Check database connection
        logger.info("Checking database connection...")
        if not check_db_connection():
            logger.error("Database connection failed")
            return
        
        # Load data from database
        logger.info("Loading ratings from database...")
        query = "SELECT user_id, movie_id, rating FROM ratings"
        df = pd.read_sql(query, engine)
        
        logger.info(f"Loaded {len(df)} ratings")
        logger.info(f"Users: {df['user_id'].nunique()}, Movies: {df['movie_id'].nunique()}")
        logger.info(f"Rating range: {df['rating'].min():.1f} - {df['rating'].max():.1f}")
        logger.info(f"Average rating: {df['rating'].mean():.2f}")
        
        # Initialize and train recommender
        recommender = SVDRecommender(n_components=settings.n_components)
        metrics = recommender.train(df, test_size=0.2, random_state=42)
        
        # Log metrics
        logger.info("=" * 50)
        logger.info("Training Results:")
        logger.info(f"  RMSE: {metrics['rmse']:.4f}")
        logger.info(f"  MAE: {metrics['mae']:.4f}")
        logger.info(f"  Explained Variance: {recommender.metadata['explained_variance_ratio']:.4f}")
        logger.info(f"  Test Predictions: {metrics['n_test_predictions']}")
        logger.info("=" * 50)
        
        # Save model
        recommender.save(settings.model_path)
        logger.info(f"Model saved to {settings.model_path}")
        
        # Log model metadata
        logger.info("Model Metadata:")
        for key, value in recommender.metadata.items():
            logger.info(f"  {key}: {value}")
        
        return recommender
        
    except Exception as e:
        logger.error(f"Training failed: {str(e)}", exc_info=True)
        raise


if __name__ == "__main__":
    train_model()
