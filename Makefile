.PHONY: help dev-up dev-down logs test test-backend test-frontend format lint build deploy-staging deploy-prod clean install

# Default target
help:
	@echo "HedgeFundFlow - Available Commands"
	@echo "==================================="
	@echo "Development:"
	@echo "  make dev-up          - Start all services with Docker Compose"
	@echo "  make dev-down        - Stop all services"
	@echo "  make logs            - View logs from all services"
	@echo "  make shell-backend   - Open shell in backend container"
	@echo "  make shell-frontend  - Open shell in frontend container"
	@echo ""
	@echo "Installation:"
	@echo "  make install         - Install all dependencies"
	@echo "  make install-backend - Install backend dependencies"
	@echo "  make install-frontend- Install frontend dependencies"
	@echo ""
	@echo "Testing:"
	@echo "  make test            - Run all tests"
	@echo "  make test-backend    - Run backend tests"
	@echo "  make test-frontend   - Run frontend tests"
	@echo "  make test-integration- Run integration tests"
	@echo "  make test-e2e        - Run end-to-end tests"
	@echo ""
	@echo "Code Quality:"
	@echo "  make format          - Format all code"
	@echo "  make lint            - Lint all code"
	@echo "  make type-check      - Run type checkers"
	@echo ""
	@echo "Database:"
	@echo "  make db-migrate      - Run database migrations"
	@echo "  make db-seed         - Seed database with sample data"
	@echo "  make db-reset        - Reset database (DESTRUCTIVE)"
	@echo ""
	@echo "Build:"
	@echo "  make build           - Build all Docker images"
	@echo "  make build-backend   - Build backend images"
	@echo "  make build-frontend  - Build frontend image"
	@echo ""
	@echo "Deployment:"
	@echo "  make deploy-staging  - Deploy to staging environment"
	@echo "  make deploy-prod     - Deploy to production environment"
	@echo ""
	@echo "Utilities:"
	@echo "  make clean           - Clean up generated files"
	@echo "  make docs            - Generate documentation"

# =============================================================================
# DEVELOPMENT
# =============================================================================

dev-up:
	@echo "Starting HedgeFundFlow development environment..."
	docker-compose up -d
	@echo "Services started. Access:"
	@echo "  Frontend: http://localhost:3000"
	@echo "  API Gateway: http://localhost:8000"
	@echo "  API Docs: http://localhost:8000/docs"
	@echo "  Grafana: http://localhost:3001"

dev-down:
	@echo "Stopping all services..."
	docker-compose down

logs:
	docker-compose logs -f

shell-backend:
	docker-compose exec api-gateway /bin/bash

shell-frontend:
	docker-compose exec frontend /bin/sh

# =============================================================================
# INSTALLATION
# =============================================================================

install: install-backend install-frontend

install-backend:
	@echo "Installing backend dependencies..."
	cd backend && pip install -e ".[dev]"

install-frontend:
	@echo "Installing frontend dependencies..."
	cd frontend && npm install

# =============================================================================
# TESTING
# =============================================================================

test:
	@echo "Running all tests..."
	$(MAKE) test-backend
	$(MAKE) test-frontend

test-backend:
	@echo "Running backend tests..."
	cd backend && pytest tests/ -v --cov=. --cov-report=html

test-frontend:
	@echo "Running frontend tests..."
	cd frontend && npm run test

test-integration:
	@echo "Running integration tests..."
	pytest tests/integration/ -v

test-e2e:
	@echo "Running E2E tests..."
	cd frontend && npm run test:e2e

# =============================================================================
# CODE QUALITY
# =============================================================================

format:
	@echo "Formatting code..."
	cd backend && black . && isort .
	cd frontend && npm run format

lint:
	@echo "Linting code..."
	cd backend && flake8 . && mypy .
	cd frontend && npm run lint

type-check:
	@echo "Running type checks..."
	cd backend && mypy .
	cd frontend && npm run type-check

# =============================================================================
# DATABASE
# =============================================================================

db-migrate:
	@echo "Running database migrations..."
	cd backend && alembic upgrade head

db-seed:
	@echo "Seeding database..."
	python scripts/seed_database.py

db-reset:
	@echo "WARNING: This will delete all data. Press Ctrl+C to cancel..."
	@sleep 5
	docker-compose down -v
	docker-compose up -d postgres timescaledb
	@sleep 5
	$(MAKE) db-migrate
	$(MAKE) db-seed

# =============================================================================
# BUILD
# =============================================================================

build: build-backend build-frontend

build-backend:
	@echo "Building backend images..."
	docker-compose build macro-engine rrg-service volsurface-service trade-constructor risk-engine data-ingestion auth-service api-gateway

build-frontend:
	@echo "Building frontend image..."
	docker-compose build frontend

# =============================================================================
# DEPLOYMENT
# =============================================================================

deploy-staging:
	@echo "Deploying to staging..."
	./scripts/deploy.sh staging

deploy-prod:
	@echo "Deploying to production..."
	@echo "WARNING: You are about to deploy to PRODUCTION. Press Ctrl+C to cancel..."
	@sleep 10
	./scripts/deploy.sh production

# =============================================================================
# UTILITIES
# =============================================================================

clean:
	@echo "Cleaning up..."
	find . -type d -name "__pycache__" -exec rm -rf {} + 2>/dev/null || true
	find . -type d -name ".pytest_cache" -exec rm -rf {} + 2>/dev/null || true
	find . -type d -name "node_modules" -exec rm -rf {} + 2>/dev/null || true
	find . -type d -name ".next" -exec rm -rf {} + 2>/dev/null || true
	find . -type f -name "*.pyc" -delete
	find . -type f -name ".coverage" -delete
	rm -rf build/ dist/ *.egg-info htmlcov/

docs:
	@echo "Generating documentation..."
	cd docs && mkdocs build

# =============================================================================
# DATA & BACKTEST
# =============================================================================

fetch-data:
	@echo "Fetching market data..."
	python scripts/fetch_historical_data.py

run-backtest:
	@echo "Running backtest..."
	python scripts/run_backtest.py

# =============================================================================
# MONITORING
# =============================================================================

metrics:
	@echo "Opening Grafana dashboard..."
	open http://localhost:3001

prometheus:
	@echo "Opening Prometheus..."
	open http://localhost:9090
