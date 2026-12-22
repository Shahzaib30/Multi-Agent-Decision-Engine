.PHONY: help dev build test lint format migrate shell

help:
	@echo "MADE — Multi-Agent Decision Engine"
	@echo ""
	@echo "  make dev       Start all services (docker-compose)"
	@echo "  make build     Build docker images"
	@echo "  make test      Run all tests"
	@echo "  make lint      Lint backend code"
	@echo "  make format    Format backend code"
	@echo "  make migrate   Run database migrations"
	@echo "  make shell     Open backend Python shell"

dev:
	docker compose up --build

build:
	docker compose build

test:
	cd backend && .venv/bin/python -m pytest tests/ -v --tb=short

lint:
	cd backend && .venv/bin/ruff check app tests

format:
	cd backend && .venv/bin/ruff format app tests && .venv/bin/ruff check --fix app tests

migrate:
	cd backend && .venv/bin/alembic upgrade head

shell:
	cd backend && .venv/bin/python -c "import asyncio; from app.main import app; print('App loaded.')"
