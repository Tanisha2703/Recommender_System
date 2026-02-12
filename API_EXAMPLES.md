# API Usage Examples

Complete examples for using the Movie Recommender System API.

## Base URL

```
http://localhost:8000
```

## Authentication

Currently, the API does not require authentication. For production, implement JWT or API key authentication.

## Endpoints

### 1. Health Check

Check if the API and database are healthy.

**Request:**
```bash
curl http://localhost:8000/api/v1/health
```

**Response:**
```json
{
  "status": "healthy",
  "timestamp": "2024-01-15T10:30:45.123456",
  "database": true,
  "model_loaded": true,
  "version": "1.0.0"
}
```

### 2. Get Recommendations

Get personalized movie recommendations for a user.

**Request:**
```bash
curl -X POST "http://localhost:8000/api/v1/recommendations" \
  -H "Content-Type: application/json" \
  -d '{
    "user_id": 1,
    "top_k": 10,
    "exclude_rated": true
  }'
```

**Response:**
```json
{
  "user_id": 1,
  "recommendations": [
    {
      "movie_id": 318,
      "title": "Shawshank Redemption, The (1994)",
      "score": 4.85,
      "genres": "Crime|Drama"
    },
    {
      "movie_id": 858,
      "title": "Godfather, The (1972)",
      "score": 4.82,
      "genres": "Crime|Drama"
    },
    {
      "movie_id": 50,
      "title": "Usual Suspects, The (1995)",
      "score": 4.78,
      "genres": "Crime|Mystery|Thriller"
    }
  ],
  "count": 3,
  "generated_at": "2024-01-15T10:30:45.123456"
}
```

**Parameters:**
- `user_id` (required): User ID (integer > 0)
- `top_k` (optional): Number of recommendations (1-100, default: 10)
- `exclude_rated` (optional): Exclude already rated movies (boolean, default: true)

**Python Example:**
```python
import requests

url = "http://localhost:8000/api/v1/recommendations"
payload = {
    "user_id": 1,
    "top_k": 5,
    "exclude_rated": True
}

response = requests.post(url, json=payload)
recommendations = response.json()

for rec in recommendations["recommendations"]:
    print(f"{rec['title']}: {rec['score']:.2f}")
```

**JavaScript Example:**
```javascript
const url = 'http://localhost:8000/api/v1/recommendations';
const payload = {
  user_id: 1,
  top_k: 5,
  exclude_rated: true
};

fetch(url, {
  method: 'POST',
  headers: {
    'Content-Type': 'application/json',
  },
  body: JSON.stringify(payload),
})
  .then(response => response.json())
  .then(data => {
    data.recommendations.forEach(rec => {
      console.log(`${rec.title}: ${rec.score.toFixed(2)}`);
    });
  });
```

### 3. Legacy Recommendation Endpoint (Deprecated)

Get recommendations using the legacy GET endpoint.

**Request:**
```bash
curl "http://localhost:8000/api/v1/recommend/1?top_k=5"
```

**Note:** This endpoint is deprecated. Use POST `/api/v1/recommendations` instead.

### 4. Analytics Summary

Get system statistics and analytics.

**Request:**
```bash
curl http://localhost:8000/api/v1/analytics/summary
```

**Response:**
```json
{
  "total_users": 610,
  "total_movies": 9742,
  "total_ratings": 100836,
  "avg_rating": 3.5,
  "avg_ratings_per_user": 165.3,
  "avg_ratings_per_movie": 10.35
}
```

**Python Example:**
```python
import requests

response = requests.get("http://localhost:8000/api/v1/analytics/summary")
stats = response.json()

print(f"Total Users: {stats['total_users']}")
print(f"Total Movies: {stats['total_movies']}")
print(f"Total Ratings: {stats['total_ratings']}")
print(f"Average Rating: {stats['avg_rating']:.2f}")
```

### 5. Model Metadata

Get information about the trained model.

**Request:**
```bash
curl http://localhost:8000/api/v1/model/metadata
```

**Response:**
```json
{
  "n_components": 20,
  "n_users": 610,
  "n_movies": 9742,
  "n_train_ratings": 80668,
  "n_test_ratings": 20168,
  "explained_variance_ratio": 0.4523,
  "rmse": 0.8745,
  "mae": 0.6821,
  "trained_at": "2024-01-15T10:00:00.000000"
}
```

### 6. Reload Model

Reload the model from disk (useful after retraining).

**Request:**
```bash
curl -X POST http://localhost:8000/api/v1/model/reload
```

**Response:**
```json
{
  "message": "Model will be reloaded on next request"
}
```

### 7. Database Statistics

Get database connection pool statistics.

**Request:**
```bash
curl http://localhost:8000/api/v1/database/stats
```

**Response:**
```json
{
  "pool_size": 5,
  "checked_in": 4,
  "checked_out": 1,
  "overflow": 0,
  "total_connections": 5
}
```

## Error Responses

### 400 Bad Request

Invalid parameters provided.

```json
{
  "error": "Invalid parameter",
  "detail": "top_k must be between 1 and 100",
  "timestamp": "2024-01-15T10:30:45.123456"
}
```

### 404 Not Found

User not found in training data.

```json
{
  "error": "User not found",
  "detail": "User 99999 not found in training data",
  "timestamp": "2024-01-15T10:30:45.123456"
}
```

### 422 Unprocessable Entity

Validation error (Pydantic).

```json
{
  "detail": [
    {
      "loc": ["body", "user_id"],
      "msg": "ensure this value is greater than 0",
      "type": "value_error.number.not_gt"
    }
  ]
}
```

### 500 Internal Server Error

Server error.

```json
{
  "error": "Internal server error",
  "detail": "Failed to generate recommendations",
  "timestamp": "2024-01-15T10:30:45.123456"
}
```

### 503 Service Unavailable

Model not loaded or database unavailable.

```json
{
  "error": "Service unavailable",
  "detail": "Model not available",
  "timestamp": "2024-01-15T10:30:45.123456"
}
```

## Complete Python Client Example

```python
import requests
from typing import List, Dict, Optional


class RecommenderClient:
    """Client for Movie Recommender API."""
    
    def __init__(self, base_url: str = "http://localhost:8000"):
        self.base_url = base_url
        self.api_prefix = "/api/v1"
    
    def health_check(self) -> Dict:
        """Check API health."""
        url = f"{self.base_url}{self.api_prefix}/health"
        response = requests.get(url)
        response.raise_for_status()
        return response.json()
    
    def get_recommendations(
        self,
        user_id: int,
        top_k: int = 10,
        exclude_rated: bool = True
    ) -> Dict:
        """Get recommendations for a user."""
        url = f"{self.base_url}{self.api_prefix}/recommendations"
        payload = {
            "user_id": user_id,
            "top_k": top_k,
            "exclude_rated": exclude_rated
        }
        response = requests.post(url, json=payload)
        response.raise_for_status()
        return response.json()
    
    def get_analytics(self) -> Dict:
        """Get system analytics."""
        url = f"{self.base_url}{self.api_prefix}/analytics/summary"
        response = requests.get(url)
        response.raise_for_status()
        return response.json()
    
    def get_model_metadata(self) -> Dict:
        """Get model metadata."""
        url = f"{self.base_url}{self.api_prefix}/model/metadata"
        response = requests.get(url)
        response.raise_for_status()
        return response.json()
    
    def reload_model(self) -> Dict:
        """Reload the model."""
        url = f"{self.base_url}{self.api_prefix}/model/reload"
        response = requests.post(url)
        response.raise_for_status()
        return response.json()


# Usage example
if __name__ == "__main__":
    client = RecommenderClient()
    
    # Check health
    health = client.health_check()
    print(f"API Status: {health['status']}")
    
    # Get recommendations
    recommendations = client.get_recommendations(user_id=1, top_k=5)
    print(f"\nTop 5 recommendations for user 1:")
    for rec in recommendations["recommendations"]:
        print(f"  - {rec['title']}: {rec['score']:.2f}")
    
    # Get analytics
    analytics = client.get_analytics()
    print(f"\nSystem Statistics:")
    print(f"  Users: {analytics['total_users']}")
    print(f"  Movies: {analytics['total_movies']}")
    print(f"  Ratings: {analytics['total_ratings']}")
    
    # Get model info
    model_info = client.get_model_metadata()
    print(f"\nModel Information:")
    print(f"  RMSE: {model_info['rmse']:.4f}")
    print(f"  MAE: {model_info['mae']:.4f}")
    print(f"  Trained: {model_info['trained_at']}")
```

## Complete JavaScript Client Example

```javascript
class RecommenderClient {
  constructor(baseUrl = 'http://localhost:8000') {
    this.baseUrl = baseUrl;
    this.apiPrefix = '/api/v1';
  }

  async healthCheck() {
    const url = `${this.baseUrl}${this.apiPrefix}/health`;
    const response = await fetch(url);
    if (!response.ok) throw new Error('Health check failed');
    return response.json();
  }

  async getRecommendations(userId, topK = 10, excludeRated = true) {
    const url = `${this.baseUrl}${this.apiPrefix}/recommendations`;
    const response = await fetch(url, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({
        user_id: userId,
        top_k: topK,
        exclude_rated: excludeRated,
      }),
    });
    if (!response.ok) throw new Error('Failed to get recommendations');
    return response.json();
  }

  async getAnalytics() {
    const url = `${this.baseUrl}${this.apiPrefix}/analytics/summary`;
    const response = await fetch(url);
    if (!response.ok) throw new Error('Failed to get analytics');
    return response.json();
  }

  async getModelMetadata() {
    const url = `${this.baseUrl}${this.apiPrefix}/model/metadata`;
    const response = await fetch(url);
    if (!response.ok) throw new Error('Failed to get model metadata');
    return response.json();
  }

  async reloadModel() {
    const url = `${this.baseUrl}${this.apiPrefix}/model/reload`;
    const response = await fetch(url, { method: 'POST' });
    if (!response.ok) throw new Error('Failed to reload model');
    return response.json();
  }
}

// Usage example
(async () => {
  const client = new RecommenderClient();

  // Check health
  const health = await client.healthCheck();
  console.log(`API Status: ${health.status}`);

  // Get recommendations
  const recommendations = await client.getRecommendations(1, 5);
  console.log('\nTop 5 recommendations for user 1:');
  recommendations.recommendations.forEach(rec => {
    console.log(`  - ${rec.title}: ${rec.score.toFixed(2)}`);
  });

  // Get analytics
  const analytics = await client.getAnalytics();
  console.log('\nSystem Statistics:');
  console.log(`  Users: ${analytics.total_users}`);
  console.log(`  Movies: ${analytics.total_movies}`);
  console.log(`  Ratings: ${analytics.total_ratings}`);
})();
```

## Rate Limiting (Future)

When rate limiting is implemented, responses will include headers:

```
X-RateLimit-Limit: 100
X-RateLimit-Remaining: 95
X-RateLimit-Reset: 1642248000
```

## Pagination (Future)

For endpoints returning large datasets:

```bash
curl "http://localhost:8000/api/v1/movies?page=1&page_size=50"
```

## Interactive API Documentation

Visit the auto-generated API documentation:

- **Swagger UI**: http://localhost:8000/api/v1/docs
- **ReDoc**: http://localhost:8000/api/v1/redoc

These provide:
- Interactive API testing
- Request/response schemas
- Example values
- Authentication (when implemented)

## Testing with Postman

Import this collection:

```json
{
  "info": {
    "name": "Movie Recommender API",
    "schema": "https://schema.getpostman.com/json/collection/v2.1.0/collection.json"
  },
  "item": [
    {
      "name": "Health Check",
      "request": {
        "method": "GET",
        "header": [],
        "url": {
          "raw": "{{base_url}}/api/v1/health",
          "host": ["{{base_url}}"],
          "path": ["api", "v1", "health"]
        }
      }
    },
    {
      "name": "Get Recommendations",
      "request": {
        "method": "POST",
        "header": [
          {
            "key": "Content-Type",
            "value": "application/json"
          }
        ],
        "body": {
          "mode": "raw",
          "raw": "{\n  \"user_id\": 1,\n  \"top_k\": 10,\n  \"exclude_rated\": true\n}"
        },
        "url": {
          "raw": "{{base_url}}/api/v1/recommendations",
          "host": ["{{base_url}}"],
          "path": ["api", "v1", "recommendations"]
        }
      }
    }
  ],
  "variable": [
    {
      "key": "base_url",
      "value": "http://localhost:8000"
    }
  ]
}
```

## Best Practices

1. **Error Handling**: Always handle errors gracefully
2. **Timeouts**: Set appropriate request timeouts
3. **Retries**: Implement retry logic for transient failures
4. **Caching**: Cache responses when appropriate
5. **Logging**: Log API requests and responses
6. **Monitoring**: Track API usage and performance

## Support

For issues or questions:
- Check API docs: http://localhost:8000/api/v1/docs
- Review logs: `docker-compose logs api`
- Test health: http://localhost:8000/api/v1/health
