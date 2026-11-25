#!/usr/bin/env bash
# Docker Compose 一键启动。
# 官方镜像库走国内代理（阿里云个人加速器仅限阿里云主机，这台机器会 403）。
# 镜像内的 pip / apt / npm 使用阿里云源。
set -euo pipefail

# 账号已在 docker 组，但当前登录会话还没带上这个组时，套接字会拒绝访问。
if [[ -z "${AIBOOK_DOCKER_SG:-}" ]] && [[ ! -w /var/run/docker.sock ]]; then
  members="$(getent group docker | awk -F: '{print $4}')"
  if [[ ",${members}," == *",${USER},"* ]]; then
    export AIBOOK_DOCKER_SG=1
    exec sg docker -c "exec $(printf '%q' "$0")$(printf ' %q' "$@")"
  fi
fi

ROOT="$(cd "$(dirname "$0")/.." && pwd)"
cd "$ROOT"

if [[ ! -f .env ]]; then
  cp .env.example .env
  echo "已生成 .env（来自 .env.example）"
fi

# 可匿名拉取 docker.io/library/* 的国内代理，按顺序尝试。
MIRROR_PREFIXES=(
  docker.m.daocloud.io/library
  dockerproxy.net/library
)

pick_mirror() {
  local prefix image
  for prefix in "${MIRROR_PREFIXES[@]}"; do
    image="${prefix}/postgres:16-alpine"
    echo "检查镜像源 ${prefix} ..." >&2
    if docker manifest inspect "$image" >/dev/null 2>&1; then
      echo "$prefix"
      return 0
    fi
  done
  echo "没有可用的国内镜像源" >&2
  return 1
}

MIRROR="$(pick_mirror)"
echo "使用镜像源: ${MIRROR}"

MIRROR_DIR="$(mktemp -d "$ROOT/run/.mirror.XXXXXX")"
cleanup() { rm -rf "$MIRROR_DIR"; }
trap cleanup EXIT

python3 - "$MIRROR" "$MIRROR_DIR" <<'PY'
import pathlib, sys
mirror, out = sys.argv[1], pathlib.Path(sys.argv[2])

app = pathlib.Path("app/Dockerfile").read_text()
app = app.replace(
    "FROM python:3.12-slim",
    f"FROM {mirror}/python:3.12-slim",
    1,
)
app = app.replace(
    "pip install -i https://pypi.tuna.tsinghua.edu.cn/simple",
    "pip install -i https://mirrors.aliyun.com/pypi/simple --trusted-host mirrors.aliyun.com",
)
apt = """RUN set -eux; \\
    for f in /etc/apt/sources.list /etc/apt/sources.list.d/debian.sources; do \\
      if [ -f "$f" ]; then \\
        sed -i -e 's|deb.debian.org|mirrors.aliyun.com|g' -e 's|security.debian.org|mirrors.aliyun.com|g' "$f"; \\
      fi; \\
    done; \\
    apt-get update \\
"""
old_apt = "RUN apt-get update \\\n"
if old_apt not in app:
    raise SystemExit("app/Dockerfile 中未找到 apt-get update，无法替换阿里云 apt 源")
app = app.replace(old_apt, apt, 1)
(out / "app.Dockerfile").write_text(app)

web = pathlib.Path("web/Dockerfile").read_text()
web = web.replace("FROM node:20-alpine", f"FROM {mirror}/node:20-alpine", 1)
web = web.replace("FROM nginx:1.27-alpine", f"FROM {mirror}/nginx:1.27-alpine", 1)
web = web.replace(
    "RUN npm config set registry https://registry.npmjs.org && npm ci",
    "RUN npm config set registry https://registry.npmmirror.com && npm ci",
    1,
)
(out / "web.Dockerfile").write_text(web)

# dockerfile 路径相对于 build context（仓库根目录）
app_df = (out / "app.Dockerfile").relative_to(pathlib.Path(".").resolve()).as_posix()
web_df = (out / "web.Dockerfile").relative_to(pathlib.Path(".").resolve()).as_posix()
(out / "compose.yml").write_text(f"""services:
  postgres:
    image: {mirror}/postgres:16-alpine
  app:
    build:
      context: {pathlib.Path('.').resolve().as_posix()}
      dockerfile: {app_df}
  web:
    build:
      context: {pathlib.Path('.').resolve().as_posix()}
      dockerfile: {web_df}
""")
PY

docker compose \
  -f deploy/docker-compose.yml \
  -f "$MIRROR_DIR/compose.yml" \
  up -d --build

WEB_IP="$(ip -4 -o addr show scope global | awk '$2 != "docker0" && $2 !~ /^br-/ { split($4, a, "/"); print a[1]; exit }')"
echo
echo "已启动："
echo "  网页  http://${WEB_IP:-localhost}"
echo "  API   http://localhost:8000/docs"
echo "  账号  E001 / E002 / A001 ，密码 123456"
echo
echo "停止: ./run/stop-docker.sh"
echo "日志: docker compose -f deploy/docker-compose.yml logs -f"
