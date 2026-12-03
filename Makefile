# Local RAG Chatbot - common tasks. Run `make help` for the list.
SHELL := /bin/bash
.DEFAULT_GOAL := help

.PHONY: help setup models dev backend frontend test lint build check

help: ## Show this help
	@grep -E '^[a-z-]+:.*## ' $(MAKEFILE_LIST) | awk -F':.*## ' '{printf "  make %-10s %s\n", $$1, $$2}'

setup: ## Install dependencies, create backend/.env and the database
	cd backend && uv sync
	@test -f backend/.env || (cp backend/.env.example backend/.env && echo "Created backend/.env")
	cd backend && uv run python manage.py migrate
	cd frontend && pnpm install

models: ## Download the default Ollama models
	ollama pull all-minilm
	ollama pull gemma4:e2b

dev: ## Run backend (port 8000) and frontend (port 5173) together; Ctrl+C stops both
	@trap 'kill 0' INT TERM EXIT; \
	(cd backend && uv run uvicorn config.asgi:application --reload --port 8000) & \
	(cd frontend && pnpm dev) & \
	wait

backend: ## Run only the Django API with uvicorn
	cd backend && uv run uvicorn config.asgi:application --reload --port 8000

frontend: ## Run only the Vite dev server
	cd frontend && pnpm dev

test: ## Backend tests (no Ollama needed)
	cd backend && uv run pytest -q

lint: ## Lint backend (ruff) and frontend (oxlint)
	cd backend && uv run ruff check . && uv run ruff format --check .
	cd frontend && pnpm lint

build: ## Type-check and build the frontend
	cd frontend && pnpm build

check: test lint build ## Everything CI would run
