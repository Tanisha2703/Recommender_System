"""
Unit tests for the SVD recommender model.
"""
import pytest
import pandas as pd
import numpy as np

from models.recommender import SVDRecommender
from utils.exceptions import ModelNotFoundError, UserNotFoundError


class TestSVDRecommender:
    """Test suite for SVDRecommender class."""
    
    def test_initialization(self):
        """Test recommender initialization."""
        recommender = SVDRecommender(n_components=10)
        assert recommender.n_components == 10
        assert recommender.svd_model is None
    
    def test_prepare_data(self, sample_ratings_data):
        """Test data preparation and filtering."""
        recommender = SVDRecommender()
        filtered_df = recommender.prepare_data(
            sample_ratings_data,
            min_user_ratings=5,
            min_movie_ratings=5
        )
        
        assert len(filtered_df) <= len(sample_ratings_data)
        assert filtered_df['user_id'].value_counts().min() >= 5
        assert filtered_df['movie_id'].value_counts().min() >= 5
    
    def test_train(self, sample_ratings_data):
        """Test model training."""
        recommender = SVDRecommender(n_components=5)
        metrics = recommender.train(sample_ratings_data, test_size=0.2)
        
        assert recommender.svd_model is not None
        assert 'rmse' in metrics
        assert 'mae' in metrics
        assert metrics['rmse'] > 0
        assert metrics['mae'] > 0
    
    def test_predict_rating(self, trained_recommender, sample_ratings_data):
        """Test rating prediction."""
        user_id = sample_ratings_data['user_id'].iloc[0]
        movie_id = sample_ratings_data['movie_id'].iloc[0]
        
        if user_id in trained_recommender.user_id_index and movie_id in trained_recommender.movie_id_columns:
            rating = trained_recommender.predict_rating(user_id, movie_id)
            assert rating is not None
            assert 0.5 <= rating <= 5.0
    
    def test_recommend(self, trained_recommender):
        """Test recommendation generation."""
        user_id = trained_recommender.user_id_index[0]
        recommendations = trained_recommender.recommend(user_id, top_k=5)
        
        assert len(recommendations) <= 5
        assert all(isinstance(movie_id, int) for movie_id, _ in recommendations)
        assert all(isinstance(score, float) for _, score in recommendations)
    
    def test_recommend_user_not_found(self, trained_recommender):
        """Test recommendation for non-existent user."""
        with pytest.raises(UserNotFoundError):
            trained_recommender.recommend(user_id=999999, top_k=5)
    
    def test_predict_without_training(self):
        """Test prediction without training."""
        recommender = SVDRecommender()
        with pytest.raises(ModelNotFoundError):
            recommender.predict_rating(1, 1)
    
    def test_save_and_load(self, trained_recommender, tmp_path):
        """Test model saving and loading."""
        model_path = tmp_path / "test_model.pkl"
        
        # Save model
        trained_recommender.save(str(model_path))
        assert model_path.exists()
        
        # Load model
        loaded_recommender = SVDRecommender.load(str(model_path))
        assert loaded_recommender.n_components == trained_recommender.n_components
        assert len(loaded_recommender.user_id_index) == len(trained_recommender.user_id_index)
        
        # Test that loaded model works
        user_id = trained_recommender.user_id_index[0]
        recommendations = loaded_recommender.recommend(user_id, top_k=5)
        assert len(recommendations) > 0
