#!/usr/bin/env bash
# 停止 Docker Compose 服务
set -euo pipefail

if [[ -z "${AIBOOK_DOCKER_SG:-}" ]] && [[ ! -w /var/run/docker.sock ]]; then
  members="$(getent group docker | awk -F: '{print $4}')"
  if [[ ",${members}," == *",${USER},"* ]]; then
    export AIBOOK_DOCKER_SG=1
    exec sg docker -c "exec $(printf '%q' "$0")$(printf ' %q' "$@")"
  fi
fi

ROOT="$(cd "$(dirname "$0")/.." && pwd)"
cd "$ROOT"

docker compose -f deploy/docker-compose.yml down

echo "Docker 服务已停止"
