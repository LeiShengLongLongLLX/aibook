#!/usr/bin/env bash
# Docker Compose 一键启动（推荐，可直接搬到 Linux）
set -euo pipefail

ROOT="$(cd "$(dirname "$0")/.." && pwd)"
cd "$ROOT"

if [[ ! -f .env ]]; then
  cp .env.example .env
  echo "已生成 .env（来自 .env.example）"
fi

docker compose -f deploy/docker-compose.yml up -d --build

echo
echo "已启动："
echo "  网页  http://localhost:8080"
echo "  API   http://localhost:8000/docs"
echo "  账号  E001 / E002 / A001 ，密码 123456"
echo
echo "停止: ./run/stop-docker.sh"
echo "日志: docker compose -f deploy/docker-compose.yml logs -f"
