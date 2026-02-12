.PHONY: help install setup test clean docker-build docker-up docker-down lint format

help:
	@echo "Available commands:"
	@echo "  make install       - Install dependencies"
	@echo "  make setup         - Run complete setup (DB + data + model)"
	@echo "  make test          - Run tests"
	@echo "  make test-cov      - Run tests with coverage"
	@echo "  make clean         - Clean generated files"
	@echo "  make docker-build  - Build Docker images"
	@echo "  make docker-up     - Start Docker services"
	@echo "  make docker-down   - Stop Docker services"
	@echo "  make lint          - Run linting"
	@echo "  make format        - Format code"
	@echo "  make run           - Run API server"

install:
	pip install -r requirements.txt

setup:
	python scripts/setup.py

test:
	pytest -v

test-cov:
	pytest --cov=. --cov-report=html --cov-report=term

clean:
	find . -type d -name "__pycache__" -exec rm -rf {} +
	find . -type f -name "*.pyc" -delete
	find . -type f -name "*.pyo" -delete
	find . -type f -name "*.log" -delete
	rm -rf .pytest_cache
	rm -rf htmlcov
	rm -rf .coverage

docker-build:
	docker-compose build

docker-up:
	docker-compose up -d

docker-down:
	docker-compose down

docker-logs:
	docker-compose logs -f

lint:
	@echo "Running linting..."
	@python -m pylint api/ models/ database/ etl/ utils/ config/ || true

format:
	@echo "Formatting code..."
	@python -m black . || true
	@python -m isort . || true

run:
	python -m uvicorn api.main:app --reload --host 0.0.0.0 --port 8000

train:
	python models/train_model.py

load-data:
	python etl/ingest_data.py
