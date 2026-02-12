# System Architecture

## Overview

This document describes the architecture of the Movie Recommender System, a production-grade application implementing SVD-based collaborative filtering.

## System Components

### 1. API Layer (FastAPI)

**Location**: `api/`

The API layer provides RESTful endpoints for client applications.

**Key Features**:
- Request/response validation with Pydantic
- Automatic OpenAPI documentation
- CORS middleware for cross-origin requests
- Custom exception handling
- Request timing middleware
- Health check endpoints

**Endpoints**:
- `POST /api/v1/recommendations` - Get personalized recommendations
- `GET /api/v1/analytics/summary` - System statistics
- `GET /api/v1/health` - Health check
- `GET /api/v1/model/metadata` - Model information
- `POST /api/v1/model/reload` - Reload trained model

### 2. Machine Learning Layer

**Location**: `models/`

Implements SVD-based collaborative filtering using scikit-learn.

**Components**:
- `SVDRecommender`: Main recommender class
- `train_model.py`: Training script with evaluation

**Algorithm**: Truncated SVD (Singular Value Decomposition)
- Matrix factorization technique
- Learns latent factors for users and items
- Efficient for sparse matrices
- Configurable number of components

**Training Process**:
1. Load ratings from database
2. Filter users/movies with minimum ratings
3. Create user-item matrix
4. Train/test split (80/20)
5. Fit TruncatedSVD model
6. Evaluate on test set (RMSE, MAE)
7. Save model with metadata

### 3. Database Layer

**Location**: `database/`

PostgreSQL database with connection pooling and health checks.

**Schema**:
```sql
users (user_id PK)
movies (movie_id PK, title, genres)
ratings (rating_id PK, user_id FK, movie_id FK, rating, timestamp)
```

**Indexes**:
- `idx_ratings_user_id` on ratings(user_id)
- `idx_ratings_movie_id` on ratings(movie_id)

**Views**:
- `vw_movie_analytics` - Movie statistics
- `vw_user_activity` - User activity
- `vw_top_movies` - Top-rated movies
- `vw_ratings_full` - Complete ratings data

**Connection Pooling**:
- Pool size: 5 (configurable)
- Max overflow: 10
- Pre-ping: Enabled (verify connections)
- Recycle: 3600s (1 hour)

### 4. ETL Pipeline

**Location**: `etl/`

Data ingestion from MovieLens CSV files.

**Process**:
1. Read movies.csv and ratings.csv
2. Validate data structure
3. Load users (unique from ratings)
4. Load movies with genres
5. Load ratings with validation
6. Batch insert with chunking

**Features**:
- Data validation
- Error handling
- Batch processing (chunks of 1000-5000)
- Progress logging

### 5. Configuration Management

**Location**: `config/`

Centralized configuration using Pydantic Settings.

**Features**:
- Environment variable loading
- Type validation
- Default values
- Computed properties (database URLs)
- 12-factor app principles

**Configuration Categories**:
- Database settings
- API settings
- Model hyperparameters
- Logging configuration
- CORS settings

### 6. Utilities

**Location**: `utils/`

Shared utilities and helpers.

**Components**:
- `logger.py`: Structured logging (JSON/text)
- `exceptions.py`: Custom exception classes

**Logging**:
- Multiple log levels (DEBUG, INFO, WARNING, ERROR)
- JSON format for production
- Text format for development
- Contextual information

## Data Flow

### Recommendation Request Flow

```
Client Request
    ↓
FastAPI Endpoint (validation)
    ↓
Dependency Injection (get_recommender, get_db)
    ↓
SVDRecommender.recommend()
    ↓
Matrix operations (NumPy)
    ↓
Database query (movie details)
    ↓
Response formatting (Pydantic)
    ↓
Client Response
```

### Training Flow

```
Training Script
    ↓
Load ratings from PostgreSQL
    ↓
Data preparation & filtering
    ↓
Train/test split
    ↓
Create user-item matrix
    ↓
Fit TruncatedSVD
    ↓
Evaluate on test set
    ↓
Save model with joblib
    ↓
Log metrics & metadata
```

## Design Patterns

### 1. Dependency Injection

FastAPI's dependency injection system manages:
- Database sessions
- Model instances
- Configuration

Benefits:
- Testability
- Loose coupling
- Resource management

### 2. Repository Pattern

Database operations abstracted through:
- Connection pooling
- Context managers
- Session management

### 3. Factory Pattern

Model loading:
- `SVDRecommender.load()` class method
- Lazy loading with caching
- Singleton pattern for API

### 4. Strategy Pattern

Configurable components:
- Logging format (JSON/text)
- Environment-based settings
- Model hyperparameters

## Scalability Considerations

### Horizontal Scaling

**API Layer**:
- Stateless design
- Multiple instances behind load balancer
- Shared database and model storage

**Recommendations**:
- Use container orchestration (Kubernetes)
- Implement API gateway
- Add Redis for caching

### Vertical Scaling

**Database**:
- Connection pooling
- Read replicas for analytics
- Partitioning for large datasets

**Model**:
- Increase SVD components for accuracy
- Batch prediction optimization
- Model serving with dedicated service

### Caching Strategy

**Potential Caching Layers**:
1. Model predictions (Redis)
2. Movie metadata (in-memory)
3. User profiles (Redis)
4. Analytics queries (materialized views)

## Security

### Current Implementation

- Environment-based secrets
- SQL injection prevention (parameterized queries)
- Input validation (Pydantic)
- CORS configuration

### Recommended Additions

- JWT authentication
- Rate limiting
- API key management
- HTTPS/TLS
- Database encryption at rest
- Audit logging

## Monitoring & Observability

### Current Metrics

- Request processing time (headers)
- Database pool statistics
- Model performance (RMSE, MAE)
- Health check endpoint

### Recommended Additions

- Prometheus metrics
- Grafana dashboards
- Distributed tracing (Jaeger)
- Error tracking (Sentry)
- Log aggregation (ELK stack)

## Deployment Architecture

### Docker Compose (Development/Small Scale)

```
┌─────────────────┐
│   API Service   │
│   (FastAPI)     │
└────────┬────────┘
         │
         ↓
┌─────────────────┐
│   PostgreSQL    │
│   (Database)    │
└─────────────────┘
```

### Production (Kubernetes)

```
┌──────────────┐
│ Load Balancer│
└──────┬───────┘
       │
   ┌───┴────┐
   │        │
┌──▼──┐  ┌──▼──┐
│ API │  │ API │  (Multiple replicas)
└──┬──┘  └──┬──┘
   │        │
   └───┬────┘
       │
┌──────▼───────┐
│  PostgreSQL  │
│  (Managed)   │
└──────────────┘
```

## Technology Stack

### Core Technologies

- **Python 3.11**: Programming language
- **FastAPI**: Web framework
- **PostgreSQL 15**: Database
- **SQLAlchemy**: ORM
- **Scikit-learn**: ML library
- **Pydantic**: Data validation
- **Docker**: Containerization

### Supporting Libraries

- **NumPy/Pandas**: Data processing
- **Joblib**: Model serialization
- **Uvicorn**: ASGI server
- **Alembic**: Database migrations
- **Pytest**: Testing framework

## Performance Characteristics

### API Response Times

- Health check: < 10ms
- Recommendations: 50-200ms (depends on top_k)
- Analytics: 100-500ms (depends on query)

### Model Training

- Small dataset (100K ratings): 1-2 minutes
- Medium dataset (1M ratings): 5-10 minutes
- Large dataset (10M+ ratings): 30+ minutes

### Database Queries

- User lookup: < 5ms (indexed)
- Movie details: < 10ms (batch query)
- Analytics aggregations: 100-1000ms

## Future Enhancements

### Short Term

1. Add user authentication
2. Implement caching layer
3. Add more recommendation algorithms
4. Improve test coverage
5. Add API rate limiting

### Medium Term

1. Real-time model updates
2. A/B testing framework
3. Recommendation explanations
4. User feedback loop
5. Advanced analytics

### Long Term

1. Deep learning models
2. Multi-modal recommendations
3. Distributed training
4. Real-time streaming
5. Personalization engine
