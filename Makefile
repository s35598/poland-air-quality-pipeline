.PHONY: help install dev-install extract transform load run dashboard test lint format clean docs dbt-docs docker-build docker-run

# Default target
help:
	@echo "Poland Air Quality Pipeline - Available Commands"
	@echo "================================================"
	@echo ""
	@echo "Setup:"
	@echo "  make install       Install production dependencies"
	@echo "  make dev-install   Install development dependencies"
	@echo ""
	@echo "Pipeline:"
	@echo "  make extract       Run data extraction from APIs"
	@echo "  make transform     Run dbt transformations"
	@echo "  make load          Load data into DuckDB"
	@echo "  make run           Run full ELT pipeline"
	@echo ""
	@echo "Dashboard:"
	@echo "  make dashboard     Launch Streamlit dashboard"
	@echo ""
	@echo "Development:"
	@echo "  make test          Run pytest tests"
	@echo "  make lint          Run ruff linter"
	@echo "  make format        Format code with ruff"
	@echo "  make clean         Remove generated files"
	@echo ""
	@echo "Documentation:"
	@echo "  make docs          Generate documentation"
	@echo "  make dbt-docs      Generate and serve dbt docs"
	@echo ""
	@echo "Docker:"
	@echo "  make docker-build  Build Docker image"
	@echo "  make docker-run    Run pipeline in Docker"

# Installation
install:
	pip install -e .

dev-install:
	pip install -e ".[dev]"
	pre-commit install || true

# Pipeline commands
extract:
	python -m src.orchestration.cli extract

transform:
	cd dbt_project && dbt run --profiles-dir .

load:
	python -m src.orchestration.cli load

run:
	python -m src.orchestration.cli run

# Dashboard
dashboard:
	streamlit run src/dashboard/app.py

# Development
test:
	pytest tests/ -v --tb=short

test-cov:
	pytest tests/ -v --cov=src --cov-report=html --cov-report=term

lint:
	ruff check src/ tests/
	ruff format --check src/ tests/

format:
	ruff check --fix src/ tests/
	ruff format src/ tests/

# Cleanup
clean:
	rm -rf data/raw/*.json data/raw/*.parquet
	rm -rf data/staging/*.parquet
	rm -rf data/marts/*.parquet
	rm -rf data/*.duckdb data/*.duckdb.wal
	rm -rf .pytest_cache .ruff_cache __pycache__
	rm -rf htmlcov .coverage
	rm -rf dbt_project/target dbt_project/dbt_packages dbt_project/logs
	find . -type d -name "__pycache__" -exec rm -rf {} + 2>/dev/null || true

# Documentation
docs:
	@echo "Documentation available in docs/ and README.md"

dbt-docs:
	cd dbt_project && dbt docs generate --profiles-dir . && dbt docs serve --profiles-dir .

# Docker
docker-build:
	docker build -t poland-air-quality-pipeline .

docker-run:
	docker run --rm -v $(PWD)/data:/app/data poland-air-quality-pipeline

# CI helpers
ci-test:
	pytest tests/ -v --tb=short -x

ci-lint:
	ruff check src/ tests/
	ruff format --check src/ tests/

dbt-build:
	cd dbt_project && dbt deps --profiles-dir . && dbt build --profiles-dir .

dbt-test:
	cd dbt_project && dbt test --profiles-dir .
