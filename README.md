# Movie Recommender System

A production-grade movie recommendation system using SVD (Singular Value Decomposition) collaborative filtering with PostgreSQL database and FastAPI.

## Features

- **SVD-based Collaborative Filtering**: Matrix factorization for personalized recommendations
- **PostgreSQL Database**: Robust data storage with connection pooling
- **FastAPI REST API**: Modern, fast API with automatic documentation
- **Comprehensive Logging**: JSON and text logging with multiple levels
- **Error Handling**: Custom exceptions and proper error responses
- **Model Evaluation**: RMSE and MAE metrics on test set
- **Docker Support**: Full containerization with docker-compose
- **Testing**: Unit and integration tests with pytest
- **Configuration Management**: Environment-based configuration with Pydantic
- **Database Migrations**: Alembic for schema versioning
- **Health Checks**: API and database health monitoring
- **CORS Support**: Configurable cross-origin resource sharing
- **Analytics Dashboard**: SQL views for BI tools

## Architecture

```
├── api/                    # FastAPI application
│   ├── main.py            # Main API application
│   ├── models.py          # Pydantic request/response models
│   └── dependencies.py    # Dependency injection
├── config/                # Configuration management
│   └── settings.py        # Pydantic settings
├── database/              # Database layer
│   ├── connection.py      # Connection pooling
│   ├── schema.sql         # Database schema
│   └── views.sql          # Analytics views
├── models/                # ML models
│   ├── recommender.py     # SVD recommender class
│   └── train_model.py     # Training script
├── etl/                   # Data pipeline
│   └── ingest_data.py     # Data ingestion
├── utils/                 # Utilities
│   ├── logger.py          # Logging configuration
│   └── exceptions.py      # Custom exceptions
├── tests/                 # Test suite
├── scripts/               # Setup scripts
└── alembic/              # Database migrations
```

## Prerequisites

- Python 3.9+
- PostgreSQL 12+
- Docker & Docker Compose (optional)

## Quick Start

### Option 1: Docker (Recommended)

1. Clone the repository and navigate to the project directory

2. Create `.env` file:
```bash
DB_HOST=postgres
DB_NAME=recommender_db
DB_USER=postgres
DB_PASSWORD=your_secure_password
DB_PORT=5432
LOG_LEVEL=INFO
ENVIRONMENT=production
```

3. Start services:
```bash
docker-compose up -d
```

4. Load data and train model:
```bash
docker-compose exec api python scripts/setup.py
```

5. Access API documentation:
- Swagger UI: http://localhost:8000/api/v1/docs
- ReDoc: http://localhost:8000/api/v1/redoc

### Option 2: Local Installation

1. Install dependencies:
```bash
pip install -r requirements.txt
```

2. Set up PostgreSQL database:
```sql
CREATE DATABASE recommender_db;
```

3. Configure environment variables in `.env`:
```ini
DB_HOST=localhost
DB_NAME=recommender_db
DB_USER=postgres
DB_PASSWORD=your_password
DB_PORT=5432
```

4. Run setup script:
```bash
python scripts/setup.py
```

5. Start API server:
```bash
python -m uvicorn api.main:app --host 0.0.0.0 --port 8000
```

## API Endpoints

### Recommendations
- `POST /api/v1/recommendations` - Get personalized recommendations
- `GET /api/v1/recommend/{user_id}` - Legacy endpoint (deprecated)

### Analytics
- `GET /api/v1/analytics/summary` - System statistics
- `GET /api/v1/model/metadata` - Model information

### Health & Monitoring
- `GET /api/v1/health` - Health check
- `GET /api/v1/database/stats` - Database pool statistics

### Model Management
- `POST /api/v1/model/reload` - Reload model after retraining

## Usage Examples

### Get Recommendations

```bash
curl -X POST "http://localhost:8000/api/v1/recommendations" \
  -H "Content-Type: application/json" \
  -d '{
    "user_id": 1,
    "top_k": 10,
    "exclude_rated": true
  }'
```

### Get Analytics

```bash
curl "http://localhost:8000/api/v1/analytics/summary"
```

### Health Check

```bash
curl "http://localhost:8000/api/v1/health"
```

## Configuration

Configuration is managed through environment variables and the `config/settings.py` file:

| Variable | Description | Default |
|----------|-------------|---------|
| `DB_HOST` | Database host | localhost |
| `DB_PORT` | Database port | 5432 |
| `DB_NAME` | Database name | recommender_db |
| `DB_USER` | Database user | postgres |
| `DB_PASSWORD` | Database password | password |
| `API_HOST` | API host | 0.0.0.0 |
| `API_PORT` | API port | 8000 |
| `LOG_LEVEL` | Logging level | INFO |
| `ENVIRONMENT` | Environment | development |
| `N_COMPONENTS` | SVD components | 20 |

## Model Training

The SVD model uses matrix factorization to learn latent factors:

1. **Data Preparation**: Filters users and movies with minimum ratings
2. **Train/Test Split**: 80/20 split for evaluation
3. **SVD Training**: TruncatedSVD with configurable components
4. **Evaluation**: RMSE and MAE on test set
5. **Persistence**: Model saved with joblib

### Retrain Model

```bash
python models/train_model.py
```

After retraining, reload the model:
```bash
curl -X POST "http://localhost:8000/api/v1/model/reload"
```

## Testing

Run the test suite:

```bash
# All tests
pytest

# With coverage
pytest --cov=. --cov-report=html

# Specific test file
pytest tests/test_recommender.py

# Verbose output
pytest -v
```

## Database Schema

### Tables

- **users**: User information
- **movies**: Movie catalog with titles and genres
- **ratings**: User-movie ratings (0.5-5.0 scale)

### Views

- **vw_movie_analytics**: Movie statistics
- **vw_user_activity**: User activity summary
- **vw_top_movies**: Highly-rated movies
- **vw_ratings_full**: Complete ratings with movie details

## Monitoring & Logging

### Logging

Logs are output in JSON format (configurable):

```json
{
  "asctime": "2024-01-15 10:30:45",
  "name": "recommender.api",
  "levelname": "INFO",
  "message": "Getting recommendations for user 123"
}
```

### Metrics

- Request processing time (X-Process-Time header)
- Database connection pool statistics
- Model performance metrics (RMSE, MAE)

## Production Deployment

### Best Practices

1. **Use Docker**: Containerized deployment for consistency
2. **Environment Variables**: Never commit secrets
3. **Database Backups**: Regular PostgreSQL backups
4. **Model Versioning**: Track model versions with metadata
5. **Monitoring**: Set up health check monitoring
6. **Load Balancing**: Use multiple API instances behind load balancer
7. **Caching**: Consider Redis for frequently accessed data
8. **Rate Limiting**: Implement API rate limiting

### Security

- Use strong database passwords
- Enable SSL for database connections
- Implement API authentication (JWT recommended)
- Use HTTPS in production
- Regular security updates

## Performance Optimization

- **Connection Pooling**: Configured in `database/connection.py`
- **Batch Predictions**: Vectorized operations with NumPy
- **Database Indexes**: On user_id and movie_id columns
- **Model Caching**: Model loaded once and cached in memory

## Troubleshooting

### Model Not Loading
```bash
# Check if model file exists
ls -la models/svd_model.pkl

# Retrain if missing
python models/train_model.py
```

### Database Connection Issues
```bash
# Test connection
python -c "from database.connection import check_db_connection; print(check_db_connection())"

# Check PostgreSQL is running
docker-compose ps postgres
```

### API Errors
```bash
# Check logs
docker-compose logs api

# Check health endpoint
curl http://localhost:8000/api/v1/health
```

## Contributing

1. Fork the repository
2. Create a feature branch
3. Make your changes
4. Add tests
5. Run test suite
6. Submit pull request

## License

MIT License

## Acknowledgments

- MovieLens dataset by GroupLens Research
- FastAPI framework
- Scikit-learn library
