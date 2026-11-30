# ontology-pipeline. Every target reads the one .env at the repo root.
COMPOSE = docker compose --env-file .env -f deploy/compose.yml
VENV = services/pipeline/.venv

.PHONY: help env setup infra migrate up down dev api cases ui test build-images

help:            ## List targets
	@grep -E '^[a-z-]+:.*##' $(MAKEFILE_LIST) | awk -F':.*## ' '{printf "  %-14s %s\n", $$1, $$2}'

env:             ## Create .env from .env.example (once)
	@test -f .env || cp .env.example .env && echo ".env ready, edit DATA_DIR and GEMINI_API_KEY"

setup: env       ## Install everything for running on your Mac (Python venv, Rust parser, UI)
	python3 -m venv $(VENV) && $(VENV)/bin/pip install -q -r services/pipeline/requirements/dev.txt -r services/pipeline/requirements/prod.txt
	cd services/mailparse && cargo build --release
	cd ui && npm ci

infra:           ## Start PostgreSQL (pgvector) and Neo4j in containers
	$(COMPOSE) up -d postgres neo4j

migrate:         ## Apply the Liquibase changelog (schemas, tables, roles, demo users)
	$(COMPOSE) run --rm --build migrate

up:              ## Run the whole stack in containers, UI on http://localhost:8080
	$(COMPOSE) up --build

down:            ## Stop containers (data volumes are kept)
	$(COMPOSE) down

dev:             ## Run the three services on your Mac against the databases in .env
	./scripts/dev.sh

api:             ## pipeline-api only (port 8001)
	cd services/pipeline && .venv/bin/uvicorn src.main:create_app --factory --reload --port 8001

cases:           ## case-service only (port 8002); needs JDK 25 and Maven
	cd services/case-service && mvn -q spring-boot:run

ui:              ## UI only (http://localhost:5173)
	cd ui && npm run dev

test:            ## Python integration tests (needs a migrated database and DATA_DIR)
	cd services/pipeline && .venv/bin/pytest -q

build-images:    ## Build the four images (for pushing to the OpenShift registry)
	$(COMPOSE) build migrate pipeline-api case-service ui
