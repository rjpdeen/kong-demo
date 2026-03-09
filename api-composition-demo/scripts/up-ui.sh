#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."

docker network create api-demo-net >/dev/null 2>&1 || true

docker compose -f docker-compose.ui.yml up --build -d