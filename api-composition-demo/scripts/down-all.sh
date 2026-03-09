#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."

docker compose -f docker-compose.ui.yml down 2>/dev/null || true
docker compose -f docker-compose.yml -f docker-compose.kong-only.yml down -v 2>/dev/null || true
docker compose -f docker-compose.yml -f docker-compose.with-bff.yml down -v 2>/dev/null || true