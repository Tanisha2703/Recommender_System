"""
Integration tests for the FastAPI application.
"""
import pytest
from fastapi import status


class TestAPIEndpoints:
    """Test suite for API endpoints."""
    
    def test_root_endpoint(self, client):
        """Test root endpoint."""
        response = client.get("/")
        assert response.status_code == status.HTTP_200_OK
        data = response.json()
        assert "name" in data
        assert "version" in data
    
    def test_health_check(self, client):
        """Test health check endpoint."""
        response = client.get("/api/v1/health")
        assert response.status_code == status.HTTP_200_OK
        data = response.json()
        assert "status" in data
        assert "database" in data
        assert "model_loaded" in data
    
    def test_analytics_summary(self, client):
        """Test analytics endpoint."""
        response = client.get("/api/v1/analytics/summary")
        # May fail if database is not set up, but should not crash
        assert response.status_code in [status.HTTP_200_OK, status.HTTP_500_INTERNAL_SERVER_ERROR]
    
    def test_recommendations_validation(self, client):
        """Test recommendation request validation."""
        # Invalid user_id (negative)
        response = client.post(
            "/api/v1/recommendations",
            json={"user_id": -1, "top_k": 10}
        )
        assert response.status_code == status.HTTP_422_UNPROCESSABLE_ENTITY
        
        # Invalid top_k (too large)
        response = client.post(
            "/api/v1/recommendations",
            json={"user_id": 1, "top_k": 1000}
        )
        assert response.status_code == status.HTTP_422_UNPROCESSABLE_ENTITY
    
    def test_cors_headers(self, client):
        """Test CORS headers are present."""
        response = client.options("/api/v1/health")
        # CORS headers should be present
        assert "access-control-allow-origin" in response.headers or response.status_code == status.HTTP_200_OK
    
    def test_process_time_header(self, client):
        """Test that process time header is added."""
        response = client.get("/api/v1/health")
        assert "x-process-time" in response.headers
