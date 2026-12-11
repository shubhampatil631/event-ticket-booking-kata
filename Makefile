.PHONY: dev test lint migrate

dev:
	docker compose up -d db
	cd backend && uv run alembic upgrade head && uv run uvicorn app.main:app --reload

test:
	docker compose up -d db-test --wait
	cd backend && uv run pytest --cov=app --cov-report=term-missing

lint:
	cd backend && uv run ruff check . && uv run mypy app tests

migrate:
	cd backend && uv run alembic upgrade head
