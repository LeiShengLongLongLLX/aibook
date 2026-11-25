#!/usr/bin/env bash
# 本机开发模式：后端 (8000) + 前端 (5173)，SQLite
set -euo pipefail

ROOT="$(cd "$(dirname "$0")/.." && pwd)"
PID_DIR="$ROOT/run/.pids"
LOG_DIR="$ROOT/run/.logs"
mkdir -p "$PID_DIR" "$LOG_DIR"

cd "$ROOT"

if [[ -f "$PID_DIR/backend.pid" ]] || [[ -f "$PID_DIR/frontend.pid" ]]; then
  echo "已有本地进程在跑，请先执行: ./run/stop-dev.sh"
  exit 1
fi

if [[ ! -f .env ]]; then
  cp .env.example .env
  echo "已生成 .env（来自 .env.example）"
fi

if [[ ! -d .venv ]]; then
  echo "创建虚拟环境 .venv ..."
  python3 -m venv .venv
fi
# shellcheck disable=SC1091
source .venv/bin/activate
pip install -q -i https://mirrors.aliyun.com/pypi/simple --trusted-host mirrors.aliyun.com -r app/requirements.txt

if [[ ! -d web/node_modules ]]; then
  echo "安装前端依赖 ..."
  (cd web && npm install --registry=https://registry.npmmirror.com)
fi

echo "启动后端 http://127.0.0.1:8000 ..."
nohup uvicorn app.main:app --reload --host 0.0.0.0 --port 8000 \
  >"$LOG_DIR/backend.log" 2>&1 &
echo $! >"$PID_DIR/backend.pid"

echo "启动前端 http://127.0.0.1:5173 ..."
(cd web && nohup npm run dev >"$LOG_DIR/frontend.log" 2>&1 & echo $! >"$PID_DIR/frontend.pid")

echo
echo "已启动："
echo "  前端  http://localhost:5173"
echo "  后端  http://localhost:8000"
echo "  文档  http://localhost:8000/docs"
echo "  账号  E001 / E002 / A001 ，密码 123456"
echo
echo "日志: $LOG_DIR/"
echo "停止: ./run/stop-dev.sh"
