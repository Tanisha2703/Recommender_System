"""
Pytest configuration and fixtures.
"""
import pytest
import pandas as pd
import numpy as np
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from fastapi.testclient import TestClient

from api.main import app
from database.connection import get_db
from models.recommender import SVDRecommender


@pytest.fixture(scope="session")
def test_database_url():
    """Test database URL."""
    return "postgresql://postgres:password@localhost:5432/recommender_test"


@pytest.fixture(scope="session")
def test_engine(test_database_url):
    """Create test database engine."""
    engine = create_engine(test_database_url)
    yield engine
    engine.dispose()


@pytest.fixture(scope="function")
def test_db(test_engine):
    """Create test database session."""
    TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=test_engine)
    db = TestingSessionLocal()
    try:
        yield db
    finally:
        db.close()


@pytest.fixture(scope="function")
def client(test_db):
    """Create test client with database override."""
    def override_get_db():
        try:
            yield test_db
        finally:
            pass
    
    app.dependency_overrides[get_db] = override_get_db
    with TestClient(app) as test_client:
        yield test_client
    app.dependency_overrides.clear()


@pytest.fixture
def sample_ratings_data():
    """Generate sample ratings data for testing."""
    np.random.seed(42)
    
    n_users = 100
    n_movies = 50
    n_ratings = 1000
    
    user_ids = np.random.randint(1, n_users + 1, n_ratings)
    movie_ids = np.random.randint(1, n_movies + 1, n_ratings)
    ratings = np.random.uniform(0.5, 5.0, n_ratings)
    
    df = pd.DataFrame({
        'user_id': user_ids,
        'movie_id': movie_ids,
        'rating': ratings
    })
    
    # Remove duplicates
    df = df.drop_duplicates(subset=['user_id', 'movie_id'])
    
    return df


@pytest.fixture
def trained_recommender(sample_ratings_data):
    """Create a trained recommender for testing."""
    recommender = SVDRecommender(n_components=5)
    recommender.train(sample_ratings_data, test_size=0.2)
    return recommender
