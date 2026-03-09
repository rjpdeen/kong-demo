#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."

docker network create api-demo-net >/dev/null 2>&1 || true

docker compose -f docker-compose.yml -f docker-compose.with-bff.yml down -v 2>/dev/null || true
docker compose -f docker-compose.yml -f docker-compose.kong-only.yml up --build -d