#!/usr/bin/env bash
# 停止 Docker Compose 服务
set -euo pipefail

ROOT="$(cd "$(dirname "$0")/.." && pwd)"
cd "$ROOT"

docker compose -f deploy/docker-compose.yml down

echo "Docker 服务已停止"
