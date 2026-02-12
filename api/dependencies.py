"""
FastAPI dependencies for dependency injection.
"""
from functools import lru_cache
from typing import Optional

from models.recommender import SVDRecommender
from config import get_settings
from utils.logger import get_logger
from utils.exceptions import ModelNotFoundError

logger = get_logger("api")
settings = get_settings()

# Global model instance
_model_instance: Optional[SVDRecommender] = None


def get_recommender() -> SVDRecommender:
    """
    Dependency to get the recommender model instance.
    Loads model on first call and caches it.
    """
    global _model_instance
    
    if _model_instance is None:
        try:
            logger.info("Loading recommender model...")
            _model_instance = SVDRecommender.load(settings.model_path)
            logger.info("Model loaded successfully")
        except Exception as e:
            logger.error(f"Failed to load model: {str(e)}")
            raise ModelNotFoundError(f"Model not available: {str(e)}")
    
    return _model_instance


def reload_model():
    """Reload the model (useful after retraining)."""
    global _model_instance
    _model_instance = None
    logger.info("Model cache cleared, will reload on next request")
