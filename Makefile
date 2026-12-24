COMPOSE := docker compose --env-file .env -f deploy/compose/docker-compose.yml
GO_SVC  := services/ingestion-gateway

.DEFAULT_GOAL := help
.PHONY: help setup up up-app up-ai down nuke ps logs topics bucket init migrate seed \
        run-core run-workers run-ingestion test test-go test-py lint fmt compose-check

help: ## Show this help
	@grep -E '^[a-zA-Z_-]+:.*?## ' $(MAKEFILE_LIST) | awk 'BEGIN{FS=":.*?## "}{printf "  \033[36m%-15s\033[0m %s\n",$$1,$$2}'

setup: ## First-time setup: .env, Python and Go dependencies
	@test -f .env || cp .env.example .env
	uv sync --all-packages
	cd $(GO_SVC) && go mod download

up: ## Start infrastructure (postgres, kafka, object storage, mail, observability)
	$(COMPOSE) up -d --wait

up-app: ## Infrastructure + ingestion-gateway, core-api, core-workers in containers
	$(COMPOSE) --profile app up -d --build --wait

up-ai: ## Infrastructure + Ollama (local model)
	$(COMPOSE) --profile ai up -d --wait

down: ## Stop everything (keeps data)
	$(COMPOSE) --profile app --profile ai down

nuke: ## Stop everything and delete all local data volumes
	$(COMPOSE) --profile app --profile ai down -v

ps: ## Show container status
	$(COMPOSE) ps

logs: ## Follow logs (make logs S=kafka)
	$(COMPOSE) logs -f $(S)

topics: ## Create Kafka topics (idempotent)
	$(COMPOSE) exec kafka /opt/phoenix/create-topics.sh

bucket: ## Create the raw-file bucket in object storage (idempotent)
	$(COMPOSE) exec seaweedfs sh -c "echo 's3.bucket.create -name $${S3_BUCKET:-phoenix-raw}' | weed shell -master=localhost:9333"

init: topics bucket ## Create topics and bucket

migrate: ## Apply core database migrations
	cd services/core && uv run alembic upgrade head

seed: ## Generate labelled demo data (W1-11)
	@echo "Generator lands in W1-11; see tools/generator/README.md"

run-core: ## Run core-api locally with reload
	cd services/core && uv run uvicorn phoenix_core.api:app --reload --port 8000

run-workers: ## Run core-workers locally
	cd services/core && uv run python -m phoenix_core.workers

run-ingestion: ## Run ingestion-gateway locally
	cd $(GO_SVC) && go run ./cmd/ingestion-gateway

test: test-go test-py ## Run all tests

test-go:
	cd $(GO_SVC) && go test ./...

test-py:
	uv run pytest -q

lint: ## Lint Go and Python
	cd $(GO_SVC) && go vet ./... && test -z "$$(gofmt -l .)"
	uv run ruff check .
	uv run ruff format --check .

fmt: ## Format Go and Python
	cd $(GO_SVC) && gofmt -w .
	uv run ruff format .
	uv run ruff check --fix .

compose-check: ## Validate the compose file
	$(COMPOSE) config -q
