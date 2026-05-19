#!/bin/bash

# ── 可配置项 ──
PYTHON="python312"
PORT=8080

SCRIPT_DIR="$(cd "$(dirname "$0")" && pwd)"
PID_FILE="/tmp/llm_gateway.pid"
LOG_FILE="${SCRIPT_DIR}/gateway.log"

# ── 加载 .env (如有) ──
if [ -f "${SCRIPT_DIR}/.env" ]; then
  set -a
  . "${SCRIPT_DIR}/.env"
  set +a
fi

# ── 检测进程 PID ──
get_pid() {
  if [ ! -f "$PID_FILE" ]; then
    return 1
  fi
  local pid
  pid=$(cat "$PID_FILE" 2>/dev/null)
  if [ -z "$pid" ]; then
    rm -f "$PID_FILE"
    return 1
  fi
  if kill -0 "$pid" 2>/dev/null; then
    echo "$pid"
    return 0
  fi
  rm -f "$PID_FILE"
  return 1
}

do_start() {
  local pid
  pid=$(get_pid)
  if [ $? -eq 0 ]; then
    echo "已在运行 (PID $pid)"
    return
  fi
  cd "$SCRIPT_DIR"
  nohup "$PYTHON" gateway.py > "$LOG_FILE" 2>&1 &
  echo $! > "$PID_FILE"
  echo "已启动 (PID $!, 端口 $PORT)"
}

do_stop() {
  local pid
  pid=$(get_pid)
  if [ $? -ne 0 ]; then
    echo "未运行"
    rm -f "$PID_FILE"
    return
  fi
  kill "$pid"
  sleep 1
  if kill -0 "$pid" 2>/dev/null; then
    kill -9 "$pid" 2>/dev/null
  fi
  rm -f "$PID_FILE"
  echo "已停止 (PID $pid)"
}

do_status() {
  local pid
  pid=$(get_pid)
  if [ $? -ne 0 ]; then
    echo "未运行"
    rm -f "$PID_FILE"
    return
  fi
  echo "运行中 PID=$pid"
  if [ -f "$LOG_FILE" ]; then
    echo ""
    echo "--- 最近 5 行日志 ---"
    tail -5 "$LOG_FILE"
  fi
}

# ── 入口 ──
CMD="$1"
if [ "$CMD" = "start" ]; then
  do_start
elif [ "$CMD" = "stop" ]; then
  do_stop
elif [ "$CMD" = "restart" ]; then
  do_stop
  do_start
elif [ "$CMD" = "status" ]; then
  do_status
else
  echo "用法: $0 {start|stop|restart|status}"
fi
