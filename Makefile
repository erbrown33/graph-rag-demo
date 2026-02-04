.PHONY: help install dev build down clean data ingest ingest-docker setup setup-all test

# Detect Python command (prefer python3 over python)
PYTHON := $(shell command -v python3 >/dev/null 2>&1 && echo "python3" || echo "python")

# Detect Python package installer (prefer uv over pip)
PYTHON_PKG_INSTALL := $(shell command -v uv >/dev/null 2>&1 && echo "uv pip install" || echo "pip install")

# Default target
help:
	@echo "Graph RAG Demo - Available Commands"
	@echo "===================================="
	@echo ""
	@echo "Quick Start:"
	@echo "  make setup-all   - Full first-time setup (start services, download data, ingest)"
	@echo "  make setup       - Download data and run ingestion (services must be running)"
	@echo ""
	@echo "Setup:"
	@echo "  make install     - Install local Python/Node dependencies"
	@echo "  make data        - Download IMDB datasets only"
	@echo "  make ingest      - Run ingestion locally (requires Python deps)"
	@echo "  make ingest-docker - Run ingestion in Docker container (preferred)"
	@echo ""
	@echo "Development:"
	@echo "  make dev         - Start all services (Docker Compose)"
	@echo "  make down        - Stop all services"
	@echo "  make logs        - View service logs"
	@echo ""
	@echo "Build:"
	@echo "  make build       - Build Docker images"
	@echo ""
	@echo "Utilities:"
	@echo "  make clean       - Remove generated files and containers"
	@echo "  make test        - Run tests"

# Install dependencies
install:
	@echo "Using package installer: $(PYTHON_PKG_INSTALL)"
	@echo "Installing backend dependencies..."
	cd backend && $(PYTHON_PKG_INSTALL) -e ".[dev]"
	@echo "Installing frontend dependencies..."
	cd frontend && npm install

# Download IMDB data
data:
	@echo "Downloading IMDB datasets..."
	chmod +x scripts/download_imdb.sh
	./scripts/download_imdb.sh ./data/raw

# Run data ingestion (local - requires Python dependencies installed)
ingest:
	@echo "Running data ingestion pipeline..."
	$(PYTHON) scripts/run_ingestion.py --data-dir ./data/raw --min-votes 500

# Run data ingestion inside Docker (preferred when using docker compose)
ingest-docker:
	@echo "Running data ingestion in Docker..."
	docker compose exec backend python /scripts/run_ingestion.py \
		--data-dir /data/raw \
		--min-votes 500 \
		--neo4j-uri bolt://neo4j:7687 \
		--chroma-host chroma \
		--chroma-port 8000

# Full setup: download data and run ingestion (services must be running)
setup: data
	@echo "Waiting for services to be healthy..."
	@sleep 5
	@$(MAKE) ingest-docker

# First-time setup: start services, download data, ingest
setup-all: dev data
	@echo "Waiting for services to be healthy..."
	@sleep 10
	@$(MAKE) ingest-docker
	@echo ""
	@echo "Setup complete! Application ready at http://localhost:3000"

# Start development environment
dev:
	@echo "Starting services with Docker Compose..."
	docker compose up -d
	@echo ""
	@echo "Services starting..."
	@echo "  - Backend API: http://localhost:8000"
	@echo "  - Frontend:    http://localhost:3000"
	@echo "  - Neo4j:       http://localhost:7474"
	@echo "  - ChromaDB:    http://localhost:8001"
	@echo ""
	@echo "Run 'make logs' to view logs"

# Start without Docker (local development)
dev-local:
	@echo "Starting backend..."
	cd backend && uvicorn app.main:app --reload --port 8000 &
	@echo "Starting frontend..."
	cd frontend && npm run dev

# Stop services
down:
	docker compose down

# View logs
logs:
	docker compose logs -f

# Build Docker images
build:
	docker compose build

# Clean up
clean:
	docker compose down -v --remove-orphans
	rm -rf backend/__pycache__ backend/**/__pycache__
	rm -rf frontend/node_modules frontend/dist
	rm -rf data/processed

# Run tests
test:
	cd backend && pytest tests/ -v
