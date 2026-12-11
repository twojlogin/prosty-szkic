#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
mkdir -p .run logs

PIDFILE=".run/czadbot.pid"
LOGFILE="logs/czadbot.log"

if [ -f "$PIDFILE" ] && kill -0 "$(cat "$PIDFILE")" 2>/dev/null; then
  echo "[start] Już działa (pid=$(cat "$PIDFILE"))."
  exit 0
fi

if [ -d ".venv" ]; then source .venv/bin/activate; fi
if [ -f ".env" ]; then set -a; source .env; set +a; fi

echo "[start] Uruchamiam CzadBot..."
nohup python3 main.py "$@" >>"$LOGFILE" 2>&1 &
echo $! > "$PIDFILE"
echo "[start] PID=$(cat "$PIDFILE") log=$LOGFILE"
