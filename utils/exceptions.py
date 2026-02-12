"""
Custom exceptions for the recommender system.
Provides clear error handling and messaging.
"""


class RecommenderException(Exception):
    """Base exception for recommender system."""
    
    def __init__(self, message: str, details: dict = None):
        self.message = message
        self.details = details or {}
        super().__init__(self.message)


class ModelNotFoundError(RecommenderException):
    """Raised when the ML model is not found or not loaded."""
    pass


class UserNotFoundError(RecommenderException):
    """Raised when a user is not found in the system."""
    pass


class MovieNotFoundError(RecommenderException):
    """Raised when a movie is not found in the system."""
    pass


class InvalidParameterError(RecommenderException):
    """Raised when invalid parameters are provided."""
    pass


class DatabaseError(RecommenderException):
    """Raised when database operations fail."""
    pass


class ModelTrainingError(RecommenderException):
    """Raised when model training fails."""
    pass
