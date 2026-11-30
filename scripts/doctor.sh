#!/usr/bin/env bash
# Checks the tools and ports the local setup needs, and says how to fix each gap. Exit 1 if anything is missing.
cd "$(dirname "$0")/.."
set -a; [ -f .env ] && . ./.env; set +a
bad=0
ok()   { printf '  ok    %s\n' "$1"; }
miss() { printf '  MISS  %s\n        fix: %s\n' "$1" "$2"; bad=1; }

echo "Tools"
command -v docker >/dev/null && docker info >/dev/null 2>&1 && ok "docker (running)" || miss "docker" "install Docker Desktop and start it"
command -v cargo  >/dev/null && ok "cargo $(cargo --version | cut -d' ' -f2)" || miss "cargo (Rust)" "curl https://sh.rustup.rs -sSf | sh   then open a new terminal"
command -v node   >/dev/null && ok "node $(node --version)" || miss "node" "brew install node@22"
command -v npm    >/dev/null && ok "npm $(npm --version)" || miss "npm" "comes with node"
command -v python3.13 >/dev/null || command -v python3 >/dev/null && ok "python3 $(python3 --version | cut -d' ' -f2)" || miss "python 3.13" "brew install python@3.13"
command -v mvn    >/dev/null && ok "maven $(mvn -v 2>/dev/null | head -1 | cut -d' ' -f3)" || miss "maven" "brew install maven"
J25=$(/usr/libexec/java_home -v 25 2>/dev/null)
[ -n "$J25" ] && ok "JDK 25 at $J25" || miss "JDK 25 (Spring Boot 4 build uses release 25)" "brew install --cask temurin@25"

echo "Ports (this project's containers and services)"
for p in "${DB_PORT:-55432}:PostgreSQL" "${NEO4J_HTTP_PORT:-17474}:Neo4j HTTP" "${NEO4J_BOLT_PORT:-17687}:Neo4j Bolt" "8001:pipeline-api" "8002:case-service" "5173:UI"; do
  port=${p%%:*}; name=${p#*:}
  who=$(lsof -nP -iTCP:"$port" -sTCP:LISTEN 2>/dev/null | awk 'NR==2{print $1" pid "$2}')
  if [ -z "$who" ]; then ok "$port free ($name)"
  elif docker ps --format '{{.Names}} {{.Ports}}' 2>/dev/null | grep -q "ontology-pipeline.*:$port->"; then ok "$port used by this project's container ($name)"
  else miss "$port in use by $who ($name)" "stop it, or change the port in .env"; fi
done
[ $bad = 0 ] && echo "All set." || { echo "Fix the MISS lines, then run the command again."; exit 1; }
