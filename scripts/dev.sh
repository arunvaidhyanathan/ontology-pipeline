#!/usr/bin/env bash
# Starts pipeline-api, case-service and the UI on this machine; Ctrl-C stops all three.
set -euo pipefail
cd "$(dirname "$0")/.."
[ -f .env ] || { echo "Missing .env: run 'make env' first"; exit 1; }

# Spring Boot 4 build targets Java 25; use it even if another JDK is the default.
JAVA_HOME=$(/usr/libexec/java_home -v 25 2>/dev/null) || { echo "JDK 25 not found: brew install --cask temurin@25"; exit 1; }
export JAVA_HOME
[ -x ui/node_modules/.bin/vite ] || { echo "UI packages missing: run 'make setup'"; exit 1; }
[ -x services/mailparse/target/release/mailparse ] || { echo "Rust parser not built: run 'make setup'"; exit 1; }

trap 'kill 0' EXIT INT TERM
(cd services/pipeline && .venv/bin/uvicorn src.main:create_app --factory --port 8001) &
(cd services/case-service && mvn -q spring-boot:run) &
(cd ui && npm run dev) &
echo "UI: http://localhost:5173   API docs: http://localhost:8001/docs"
wait
