# Quick Start Guide

Get the Movie Recommender System up and running in 5 minutes!

## Prerequisites

- Python 3.9+
- PostgreSQL 12+
- MovieLens dataset CSV files in `data/` directory

## Installation Steps

### 1. Install Dependencies

```bash
pip install -r requirements.txt
```

### 2. Configure Database

Create `.env` file:

```ini
DB_HOST=localhost
DB_NAME=recommender_db
DB_USER=postgres
DB_PASSWORD=your_password
DB_PORT=5432
```

### 3. Create Database

```bash
# Using psql
psql -U postgres -c "CREATE DATABASE recommender_db;"

# Or using createdb
createdb -U postgres recommender_db
```

### 4. Run Setup

```bash
python scripts/setup.py
```

This will:
- ✓ Create database schema
- ✓ Load data from CSV files
- ✓ Create analytics views
- ✓ Train the SVD model

### 5. Start API

```bash
python -m uvicorn api.main:app --reload --host 0.0.0.0 --port 8000
```

### 6. Test API

Open your browser:
- API Docs: http://localhost:8000/api/v1/docs
- Health Check: http://localhost:8000/api/v1/health

## Quick Test

### Get Recommendations

```bash
curl -X POST "http://localhost:8000/api/v1/recommendations" \
  -H "Content-Type: application/json" \
  -d '{"user_id": 1, "top_k": 5}'
```

### Get Analytics

```bash
curl "http://localhost:8000/api/v1/analytics/summary"
```

## Docker Quick Start

Even faster with Docker!

```bash
# Start everything
docker-compose up -d

# Run setup (first time only)
docker-compose exec api python scripts/setup.py

# View logs
docker-compose logs -f api
```

Access API at http://localhost:8000

## Common Commands

```bash
# Retrain model
python models/train_model.py

# Reload data
python etl/ingest_data.py

# Run tests
pytest

# Check health
curl http://localhost:8000/api/v1/health
```

## Troubleshooting

**Database connection error?**
- Check PostgreSQL is running: `pg_isready`
- Verify credentials in `.env`

**Model not found?**
- Run training: `python models/train_model.py`

**Port already in use?**
- Change `API_PORT` in `.env`
- Or kill process: `lsof -ti:8000 | xargs kill`

## Next Steps

- Read [README.md](README.md) for detailed documentation
- Check [ARCHITECTURE.md](ARCHITECTURE.md) for system design
- See [DEPLOYMENT.md](DEPLOYMENT.md) for production deployment

## Need Help?

- Check logs: `docker-compose logs api`
- Review API docs: http://localhost:8000/api/v1/docs
- Test health endpoint: http://localhost:8000/api/v1/health
