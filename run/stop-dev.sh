#!/usr/bin/env bash
# 停止本机开发模式进程
set -euo pipefail

ROOT="$(cd "$(dirname "$0")/.." && pwd)"
PID_DIR="$ROOT/run/.pids"

kill_tree() {
  local pid="$1"
  local children
  children="$(pgrep -P "$pid" 2>/dev/null || true)"
  for c in $children; do
    kill_tree "$c"
  done
  kill "$pid" 2>/dev/null || true
}

stop_pid() {
  local name="$1"
  local file="$PID_DIR/$name.pid"
  if [[ ! -f "$file" ]]; then
    echo "$name: 未找到 pid 文件"
    return 0
  fi
  local pid
  pid="$(cat "$file")"
  if kill -0 "$pid" 2>/dev/null; then
    kill_tree "$pid"
    sleep 0.3
    kill -9 "$pid" 2>/dev/null || true
    echo "$name: 已停止 (pid=$pid)"
  else
    echo "$name: 进程已不存在 (pid=$pid)"
  fi
  rm -f "$file"
}

stop_pid backend
stop_pid frontend

# 兜底：按端口清理残留
for port in 8000 5173; do
  pids="$(lsof -ti tcp:"$port" 2>/dev/null || true)"
  if [[ -n "$pids" ]]; then
    echo "清理端口 $port: $pids"
    # shellcheck disable=SC2086
    kill $pids 2>/dev/null || true
  fi
done

echo "本机开发服务已停止"
