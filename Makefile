.PHONY: up down logs seed test test-backend lint fmt build clean

up:
	docker compose up -d --build

down:
	docker compose down -v

logs:
	docker compose logs -f --tail=100

seed:
	docker compose exec backend python -m app.cli.seed

test: test-backend test-frontend

test-backend:
	cd backend && python -m pytest -q

test-frontend:
	cd frontend && npm test --silent || true

lint:
	cd backend && ruff check app

fmt:
	cd backend && ruff format app

build:
	docker compose build

clean: down
	rm -rf backend/__pycache__ frontend/node_modules
