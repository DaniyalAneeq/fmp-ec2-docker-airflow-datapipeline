.PHONY: help setup start stop restart logs clean test lint format deploy

# Default target
.DEFAULT_GOAL := help

# Variables
DOCKER_COMPOSE := docker-compose -f docker/docker-compose.yml
DOCKER_COMPOSE_DEV := docker-compose -f docker/docker-compose.yml -f docker/docker-compose.dev.yml
PYTHON := python3
PIP := pip3

help: ## Show this help message
	@echo "FMP Stock Data Pipeline - Make Commands"
	@echo ""
	@echo "Usage: make [target]"
	@echo ""
	@echo "Targets:"
	@grep -E '^[a-zA-Z_-]+:.*?## .*$$' $(MAKEFILE_LIST) | sort | awk 'BEGIN {FS = ":.*?## "}; {printf "  \033[36m%-20s\033[0m %s\n", $$1, $$2}'

# Setup commands
setup: ## Initial setup (create .env, install dependencies)
	@echo "Setting up project..."
	@if [ ! -f .env ]; then cp .env.example .env; echo "Created .env file - please configure it"; fi
	@$(PIP) install -r requirements.txt
	@$(PIP) install -r requirements-dev.txt
	@$(PIP) install -r requirements-test.txt
	@echo "Setup complete!"

setup-hooks: ## Install pre-commit hooks
	@echo "Installing pre-commit hooks..."
	@pre-commit install
	@echo "Pre-commit hooks installed!"

# Docker commands
build: ## Build Docker images
	@echo "Building Docker images..."
	@cd docker && docker-compose build

start: ## Start all services
	@echo "Starting services..."
	@cd docker && $(DOCKER_COMPOSE) up -d
	@echo "Services started! Access Airflow at http://localhost:8080"

start-dev: ## Start services in development mode
	@echo "Starting services in development mode..."
	@cd docker && $(DOCKER_COMPOSE_DEV) up -d
	@echo "Development services started!"

stop: ## Stop all services
	@echo "Stopping services..."
	@cd docker && docker-compose down
	@echo "Services stopped!"

restart: ## Restart all services
	@echo "Restarting services..."
	@cd docker && docker-compose restart
	@echo "Services restarted!"

logs: ## View logs from all services
	@cd docker && docker-compose logs -f

logs-scheduler: ## View scheduler logs
	@cd docker && docker-compose logs -f airflow-scheduler

logs-webserver: ## View webserver logs
	@cd docker && docker-compose logs -f airflow-webserver

logs-worker: ## View worker logs
	@cd docker && docker-compose logs -f airflow-worker

ps: ## Show running containers
	@cd docker && docker-compose ps

# Testing commands
test: ## Run all tests
	@echo "Running tests..."
	@pytest

test-unit: ## Run unit tests only
	@echo "Running unit tests..."
	@pytest tests/unit/

test-integration: ## Run integration tests only
	@echo "Running integration tests..."
	@pytest tests/integration/

test-coverage: ## Run tests with coverage report
	@echo "Running tests with coverage..."
	@pytest --cov=dags --cov=plugins --cov-report=html --cov-report=term
	@echo "Coverage report generated in htmlcov/index.html"

# Code quality commands
lint: ## Run linting (flake8, pylint)
	@echo "Running linters..."
	@flake8 dags/ plugins/ tests/
	@pylint dags/ plugins/ tests/

format: ## Format code (black, isort)
	@echo "Formatting code..."
	@black dags/ plugins/ tests/
	@isort dags/ plugins/ tests/
	@echo "Code formatted!"

format-check: ## Check code formatting without making changes
	@echo "Checking code formatting..."
	@black --check dags/ plugins/ tests/
	@isort --check-only dags/ plugins/ tests/

type-check: ## Run type checking (mypy)
	@echo "Running type checker..."
	@mypy dags/ plugins/ tests/

quality: format lint type-check ## Run all code quality checks

# Airflow commands
airflow-shell: ## Open Airflow CLI shell
	@cd docker && docker-compose exec airflow-webserver bash

airflow-db-upgrade: ## Upgrade Airflow database
	@cd docker && docker-compose exec airflow-webserver airflow db upgrade

airflow-db-reset: ## Reset Airflow database (WARNING: deletes all data)
	@echo "WARNING: This will delete all Airflow data!"
	@read -p "Are you sure? [y/N] " -n 1 -r; \
	if [[ $$REPLY =~ ^[Yy]$$ ]]; then \
		cd docker && docker-compose down -v && docker-compose up -d; \
	fi

airflow-connections: ## List Airflow connections
	@cd docker && docker-compose exec airflow-webserver airflow connections list

airflow-variables: ## List Airflow variables
	@cd docker && docker-compose exec airflow-webserver airflow variables list

airflow-dags: ## List Airflow DAGs
	@cd docker && docker-compose exec airflow-webserver airflow dags list

airflow-trigger: ## Trigger DAG manually (usage: make airflow-trigger DAG=fmp_stock_pipeline)
	@cd docker && docker-compose exec airflow-webserver airflow dags trigger $(DAG)

# Cleanup commands
clean: ## Clean up temporary files
	@echo "Cleaning up..."
	@find . -type d -name "__pycache__" -exec rm -rf {} + 2>/dev/null || true
	@find . -type f -name "*.pyc" -delete
	@find . -type f -name "*.pyo" -delete
	@find . -type f -name "*.egg-info" -exec rm -rf {} + 2>/dev/null || true
	@find . -type d -name ".pytest_cache" -exec rm -rf {} + 2>/dev/null || true
	@find . -type d -name ".mypy_cache" -exec rm -rf {} + 2>/dev/null || true
	@find . -type d -name "htmlcov" -exec rm -rf {} + 2>/dev/null || true
	@find . -type f -name ".coverage" -delete
	@echo "Cleanup complete!"

clean-all: clean stop ## Clean everything including Docker volumes
	@echo "Removing Docker volumes..."
	@cd docker && docker-compose down -v
	@echo "All cleaned!"

# Deployment commands
deploy-ec2: ## Deploy to EC2 (requires SSH access)
	@echo "Deploying to EC2..."
	@bash scripts/deploy/deploy_to_ec2.sh

validate-env: ## Validate environment configuration
	@echo "Validating environment..."
	@$(PYTHON) scripts/utils/validate_env.py

health-check: ## Run health checks
	@echo "Running health checks..."
	@$(PYTHON) scripts/utils/health_check.py

# Documentation commands
docs-serve: ## Serve documentation locally
	@echo "Documentation available in docs/ directory"
	@echo "Open docs/architecture.md, docs/deployment.md, etc."

# Development commands
dev-setup: setup setup-hooks ## Complete development setup
	@echo "Development environment ready!"

dev-test: format lint test ## Run all development checks

# Git commands
git-status: ## Show git status
	@git status

git-clean: ## Remove untracked files (dry run)
	@git clean -n

# Info commands
info: ## Show project information
	@echo "FMP Stock Data Pipeline"
	@echo "======================"
	@echo ""
	@echo "Python version: $$($(PYTHON) --version)"
	@echo "Docker version: $$(docker --version)"
	@echo "Docker Compose version: $$(docker-compose --version)"
	@echo ""
	@echo "Project structure:"
	@tree -L 2 -I '__pycache__|*.pyc|venv|.git' || ls -la

version: ## Show versions of key dependencies
	@echo "Dependency Versions:"
	@echo "==================="
	@$(PYTHON) -c "import airflow; print(f'Airflow: {airflow.__version__}')" 2>/dev/null || echo "Airflow: Not installed"
	@$(PYTHON) -c "import pytest; print(f'Pytest: {pytest.__version__}')" 2>/dev/null || echo "Pytest: Not installed"
	@$(PYTHON) -c "import black; print(f'Black: {black.__version__}')" 2>/dev/null || echo "Black: Not installed"
