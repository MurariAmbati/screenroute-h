.PHONY: help setup dev test lint format clean docker-up docker-down seed benchmark

help: ## Show this help
	@grep -E '^[a-zA-Z_-]+:.*?## .*$$' $(MAKEFILE_LIST) | sort | awk 'BEGIN {FS = ":.*?## "}; {printf "\033[36m%-20s\033[0m %s\n", $$1, $$2}'

setup: ## Install all dependencies
	pip install -e ".[ml,dev]"
	cd frontend && npm install
	pre-commit install

dev: ## Start development environment
	docker-compose -f docker-compose.dev.yml up -d
	@echo "Services started. Run backend and frontend separately."

dev-backend: ## Start backend dev server
	uvicorn backend.app.main:app --host 0.0.0.0 --port 8000 --reload

dev-frontend: ## Start frontend dev server
	cd frontend && npm run dev

test: ## Run all tests
	pytest backend/tests/ ml/tests/ -v --tb=short

test-backend: ## Run backend tests only
	pytest backend/tests/ -v --tb=short

test-ml: ## Run ML tests only
	pytest ml/tests/ -v --tb=short

lint: ## Run linters
	ruff check backend/ ml/ clinical/ simulation/ data/ scripts/
	mypy backend/app/ --ignore-missing-imports
	cd frontend && npm run lint

format: ## Format code
	black backend/ ml/ clinical/ simulation/ data/ scripts/
	ruff check --fix backend/ ml/ clinical/ simulation/ data/ scripts/
	cd frontend && npm run format

clean: ## Clean build artifacts
	find . -type d -name __pycache__ -exec rm -rf {} + 2>/dev/null || true
	find . -type d -name .pytest_cache -exec rm -rf {} + 2>/dev/null || true
	find . -type d -name .mypy_cache -exec rm -rf {} + 2>/dev/null || true
	rm -rf dist/ build/ *.egg-info

docker-up: ## Start full Docker stack
	docker-compose up -d

docker-down: ## Stop Docker stack
	docker-compose down

seed: ## Seed demo data
	python scripts/generate_demo_patients.py
	python infrastructure/scripts/seed_fhir_data.py
	python infrastructure/scripts/seed_demo_data.py

benchmark: ## Run benchmark suite
	python benchmarks/runners/run_all_benchmarks.py

download-data: ## Download public datasets
	python scripts/download_all_data.py

preprocess: ## Preprocess all datasets
	python scripts/preprocess_all.py
