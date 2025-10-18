# RAG Engine Makefile

.PHONY: help install setup run test clean docker-build docker-up docker-down migrate

# Default target
help:
	@echo "Available commands:"
	@echo "  install     - Install Python dependencies"
	@echo "  setup       - Set up the application (install + migrate + init)"
	@echo "  run         - Run the application"
	@echo "  test        - Run tests"
	@echo "  clean       - Clean up temporary files"
	@echo "  docker-build - Build Docker images"
	@echo "  docker-up   - Start Docker services"
	@echo "  docker-down - Stop Docker services"
	@echo "  migrate     - Run database migrations"
	@echo "  init-faiss  - Initialize FAISS vector store"
	@echo "  worker      - Start Celery worker"
	@echo "  flower      - Start Celery Flower monitoring"

# Install dependencies
install:
	pip install -r requirements.txt

# Set up the application
setup: install migrate init-faiss
	@echo "Application setup complete!"

# Run the application
run:
	uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload

# Run tests
test:
	python scripts/test_system.py

# Clean up
clean:
	find . -type f -name "*.pyc" -delete
	find . -type d -name "__pycache__" -delete
	find . -type d -name "*.egg-info" -exec rm -rf {} +
	rm -rf build/
	rm -rf dist/
	rm -rf .pytest_cache/
	rm -rf .coverage

# Database migration
migrate:
	python scripts/migrate.py

# Initialize FAISS
init-faiss:
	python scripts/init_faiss.py

# Start Celery worker
worker:
	celery -A app.worker worker --loglevel=info

# Start Celery Flower
flower:
	celery -A app.worker flower --port=5555

# Docker commands
docker-build:
	docker-compose build

docker-up:
	docker-compose up -d

docker-down:
	docker-compose down

docker-logs:
	docker-compose logs -f

# Production Docker commands
docker-prod-build:
	docker-compose -f docker-compose.prod.yml build

docker-prod-up:
	docker-compose -f docker-compose.prod.yml up -d

docker-prod-down:
	docker-compose -f docker-compose.prod.yml down

# Development commands
dev-setup: install
	@echo "Setting up development environment..."
	@echo "Please configure your .env file with:"
	@echo "  - DATABASE_URL"
	@echo "  - REDIS_URL"
	@echo "  - OPENAI_API_KEY"
	@echo "  - SECRET_KEY"

# Health check
health:
	curl -f http://localhost:8000/health || echo "Service not running"

# Quick start for development
quick-start: docker-up
	@echo "Waiting for services to start..."
	sleep 10
	@echo "Services should be running at:"
	@echo "  - API: http://localhost:8000"
	@echo "  - Docs: http://localhost:8000/docs"
	@echo "  - Flower: http://localhost:5555"
