"""
SVD-based collaborative filtering recommender system.
Implements industry-standard ML practices including model versioning and evaluation.
"""
import numpy as np
import pandas as pd
from sklearn.decomposition import TruncatedSVD
from sklearn.model_selection import train_test_split
from sklearn.metrics import mean_squared_error, mean_absolute_error
import joblib
from typing import List, Dict, Tuple, Optional
from datetime import datetime
import os

from config import get_settings
from utils.logger import get_logger
from utils.exceptions import ModelNotFoundError, ModelTrainingError, UserNotFoundError

logger = get_logger("recommender")
settings = get_settings()


class SVDRecommender:
    """
    SVD-based collaborative filtering recommender.
    
    Uses matrix factorization to learn latent factors for users and items,
    enabling personalized recommendations.
    """
    
    def __init__(self, n_components: int = None):
        """
        Initialize recommender.
        
        Args:
            n_components: Number of latent factors (default from settings)
        """
        self.n_components = n_components or settings.n_components
        self.svd_model: Optional[TruncatedSVD] = None
        self.user_id_index: Optional[pd.Index] = None
        self.movie_id_columns: Optional[pd.Index] = None
        self.matrix_reduced: Optional[np.ndarray] = None
        self.metadata: Dict = {}
        
    def prepare_data(
        self,
        ratings_df: pd.DataFrame,
        min_user_ratings: int = None,
        min_movie_ratings: int = None
    ) -> pd.DataFrame:
        """
        Prepare and filter ratings data.
        
        Args:
            ratings_df: DataFrame with user_id, movie_id, rating columns
            min_user_ratings: Minimum ratings per user
            min_movie_ratings: Minimum ratings per movie
            
        Returns:
            Filtered DataFrame
        """
        min_user_ratings = min_user_ratings or settings.min_ratings_per_user
        min_movie_ratings = min_movie_ratings or settings.min_ratings_per_movie
        
        logger.info(f"Initial ratings: {len(ratings_df)}")
        
        # Filter users with minimum ratings
        user_counts = ratings_df['user_id'].value_counts()
        valid_users = user_counts[user_counts >= min_user_ratings].index
        ratings_df = ratings_df[ratings_df['user_id'].isin(valid_users)]
        
        # Filter movies with minimum ratings
        movie_counts = ratings_df['movie_id'].value_counts()
        valid_movies = movie_counts[movie_counts >= min_movie_ratings].index
        ratings_df = ratings_df[ratings_df['movie_id'].isin(valid_movies)]
        
        logger.info(f"Filtered ratings: {len(ratings_df)}")
        logger.info(f"Users: {ratings_df['user_id'].nunique()}, Movies: {ratings_df['movie_id'].nunique()}")
        
        return ratings_df
    
    def train(
        self,
        ratings_df: pd.DataFrame,
        test_size: float = 0.2,
        random_state: int = 42
    ) -> Dict[str, float]:
        """
        Train the SVD model with train/test split for evaluation.
        
        Args:
            ratings_df: DataFrame with user_id, movie_id, rating
            test_size: Proportion of data for testing
            random_state: Random seed for reproducibility
            
        Returns:
            Dictionary with evaluation metrics
        """
        try:
            logger.info("Starting model training...")
            
            # Prepare data
            ratings_df = self.prepare_data(ratings_df)
            
            # Train/test split
            train_df, test_df = train_test_split(
                ratings_df,
                test_size=test_size,
                random_state=random_state
            )
            
            logger.info(f"Train size: {len(train_df)}, Test size: {len(test_df)}")
            
            # Create user-item matrix
            logger.info("Creating user-item matrix...")
            user_movie_matrix = train_df.pivot(
                index='user_id',
                columns='movie_id',
                values='rating'
            ).fillna(0)
            
            self.user_id_index = user_movie_matrix.index
            self.movie_id_columns = user_movie_matrix.columns
            
            # Train SVD
            logger.info(f"Training SVD with {self.n_components} components...")
            self.svd_model = TruncatedSVD(
                n_components=self.n_components,
                random_state=random_state
            )
            self.matrix_reduced = self.svd_model.fit_transform(user_movie_matrix.values)
            
            # Evaluate on test set
            metrics = self._evaluate(test_df, user_movie_matrix)
            
            # Store metadata
            self.metadata = {
                'n_components': self.n_components,
                'n_users': len(self.user_id_index),
                'n_movies': len(self.movie_id_columns),
                'n_train_ratings': len(train_df),
                'n_test_ratings': len(test_df),
                'explained_variance_ratio': float(self.svd_model.explained_variance_ratio_.sum()),
                'trained_at': datetime.now().isoformat(),
                **metrics
            }
            
            logger.info(f"Training complete. Metrics: {metrics}")
            return metrics
            
        except Exception as e:
            logger.error(f"Model training failed: {str(e)}")
            raise ModelTrainingError(f"Failed to train model: {str(e)}")
    
    def _evaluate(self, test_df: pd.DataFrame, train_matrix: pd.DataFrame) -> Dict[str, float]:
        """
        Evaluate model on test set.
        
        Args:
            test_df: Test ratings DataFrame
            train_matrix: Training user-item matrix
            
        Returns:
            Dictionary with RMSE and MAE
        """
        predictions = []
        actuals = []
        
        for _, row in test_df.iterrows():
            user_id = row['user_id']
            movie_id = row['movie_id']
            actual_rating = row['rating']
            
            # Only evaluate if user and movie are in training set
            if user_id in self.user_id_index and movie_id in self.movie_id_columns:
                pred_rating = self.predict_rating(user_id, movie_id)
                if pred_rating is not None:
                    predictions.append(pred_rating)
                    actuals.append(actual_rating)
        
        if len(predictions) > 0:
            rmse = np.sqrt(mean_squared_error(actuals, predictions))
            mae = mean_absolute_error(actuals, predictions)
        else:
            rmse = mae = float('inf')
        
        return {
            'rmse': float(rmse),
            'mae': float(mae),
            'n_test_predictions': len(predictions)
        }
    
    def predict_rating(self, user_id: int, movie_id: int) -> Optional[float]:
        """
        Predict rating for a user-movie pair.
        
        Args:
            user_id: User ID
            movie_id: Movie ID
            
        Returns:
            Predicted rating or None if not possible
        """
        if self.svd_model is None:
            raise ModelNotFoundError("Model not trained")
        
        if user_id not in self.user_id_index or movie_id not in self.movie_id_columns:
            return None
        
        user_idx = self.user_id_index.get_loc(user_id)
        movie_idx = self.movie_id_columns.get_loc(movie_id)
        
        user_factors = self.matrix_reduced[user_idx]
        movie_factors = self.svd_model.components_[:, movie_idx]
        
        predicted_rating = np.dot(user_factors, movie_factors)
        
        # Clip to valid rating range
        return float(np.clip(predicted_rating, 0.5, 5.0))
    
    def recommend(
        self,
        user_id: int,
        top_k: int = None,
        exclude_rated: bool = True,
        rated_movies: List[int] = None
    ) -> List[Tuple[int, float]]:
        """
        Generate top-K recommendations for a user.
        
        Args:
            user_id: User ID
            top_k: Number of recommendations (default from settings)
            exclude_rated: Whether to exclude already rated movies
            rated_movies: List of movie IDs already rated by user
            
        Returns:
            List of (movie_id, predicted_score) tuples
        """
        if self.svd_model is None:
            raise ModelNotFoundError("Model not trained")
        
        if user_id not in self.user_id_index:
            raise UserNotFoundError(f"User {user_id} not found in training data")
        
        top_k = top_k or settings.default_top_k
        
        # Get user latent factors
        user_idx = self.user_id_index.get_loc(user_id)
        user_factors = self.matrix_reduced[user_idx].reshape(1, -1)
        
        # Predict ratings for all movies
        predicted_ratings = np.dot(user_factors, self.svd_model.components_)[0]
        
        # Create series with movie IDs
        predictions = pd.Series(predicted_ratings, index=self.movie_id_columns)
        
        # Exclude already rated movies
        if exclude_rated and rated_movies:
            predictions = predictions.drop(rated_movies, errors='ignore')
        
        # Get top K
        top_recommendations = predictions.nlargest(top_k)
        
        return [(int(movie_id), float(score)) for movie_id, score in top_recommendations.items()]
    
    def get_similar_movies(self, movie_id: int, top_k: int = 10) -> List[Tuple[int, float]]:
        """
        Find similar movies based on item-item similarity in the latent space.
        
        Args:
            movie_id: ID of the movie to find similarities for
            top_k: Number of similar movies to return
            
        Returns:
            List of (movie_id, similarity_score) tuples
        """
        if self.svd_model is None:
            raise ModelNotFoundError("Model not trained")
            
        if movie_id not in self.movie_id_columns:
            return [] # Movie not in training data
            
        # Get column index for the movie
        col_idx = self.movie_id_columns.get_loc(movie_id)
        
        # Get feature vector (n_components,)
        movie_vector = self.svd_model.components_[:, col_idx]
        
        # Calculate cosine similarity with all other movies
        # Norm of the input movie
        movie_norm = np.linalg.norm(movie_vector)
        
        # Norms of all movies (pre-calculate or calculate on fly)
        # For efficiency, we calculate on fly here, but could be cached
        all_norms = np.linalg.norm(self.svd_model.components_, axis=0)
        all_norms[all_norms == 0] = 1e-10 # Avoid init division by zero
        
        # Dot product
        dot_products = np.dot(movie_vector, self.svd_model.components_)
        
        # Cosine similarity
        similarities = dot_products / (movie_norm * all_norms)
        
        # Get top K indices (sorting desc)
        # We start from -2 to skip the movie itself (dist=1.0) which is usually at -1
        # But we need to be careful if multiple movies have 1.0 or if it's not the last one after sort
        # Safer: Get top K+1, filter out self
        
        top_indices = np.argsort(similarities)[-(top_k+1):][::-1]
        
        results = []
        for idx in top_indices:
            found_movie_id = self.movie_id_columns[idx]
            if found_movie_id != movie_id:
                results.append((int(found_movie_id), float(similarities[idx])))
                if len(results) >= top_k:
                    break
                    
        return results
    
    def save(self, filepath: str = None):
        """
        Save model to disk.
        
        Args:
            filepath: Path to save model (default from settings)
        """
        if self.svd_model is None:
            raise ModelNotFoundError("No model to save")
        
        filepath = filepath or settings.model_path
        os.makedirs(os.path.dirname(filepath), exist_ok=True)
        
        model_data = {
            'svd_model': self.svd_model,
            'user_id_index': self.user_id_index,
            'movie_id_columns': self.movie_id_columns,
            'matrix_reduced': self.matrix_reduced,
            'n_components': self.n_components,
            'metadata': self.metadata
        }
        
        joblib.dump(model_data, filepath)
        logger.info(f"Model saved to {filepath}")
    
    @classmethod
    def load(cls, filepath: str = None) -> 'SVDRecommender':
        """
        Load model from disk.
        
        Args:
            filepath: Path to load model from (default from settings)
            
        Returns:
            Loaded SVDRecommender instance
        """
        filepath = filepath or settings.model_path
        
        if not os.path.exists(filepath):
            raise ModelNotFoundError(f"Model file not found: {filepath}")
        
        model_data = joblib.load(filepath)
        
        recommender = cls(n_components=model_data.get('n_components', settings.n_components))
        recommender.svd_model = model_data['svd_model']
        recommender.user_id_index = model_data['user_id_index']
        recommender.movie_id_columns = model_data['movie_id_columns']
        recommender.matrix_reduced = model_data['matrix_reduced']
        recommender.metadata = model_data.get('metadata', {})
        
        logger.info(f"Model loaded from {filepath}")
        return recommender
