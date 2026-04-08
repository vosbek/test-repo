.PHONY: dev-backend dev-frontend test-backend test-e2e test-smoke build up down install

install:
	cd backend && pip install -e ".[dev]"

dev-backend:
	cd backend && uvicorn app.main:app --reload --port 8000

dev-frontend:
	cd frontend && npm run dev

test-backend:
	cd backend && pytest tests/ -v --cov=app --cov-report=term-missing

test-smoke:
	cd backend && pytest tests/smoke/ -v

test-e2e:
	cd frontend && npx playwright test

build:
	docker-compose build

up:
	docker-compose up -d

down:
	docker-compose down
