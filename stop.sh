#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
PIDFILE=".run/irc-szkic.pid"
if [ ! -f "$PIDFILE" ]; then echo "[stop] Brak PID file."; exit 0; fi
pid="$(cat "$PIDFILE")"
if kill -0 "$pid" 2>/dev/null; then
  echo "[stop] Zatrzymuję pid=$pid..."
  kill "$pid" || true
  sleep 1
  kill -0 "$pid" 2>/dev/null && kill -9 "$pid" || true
else
  echo "[stop] Proces nie działa."
fi
rm -f "$PIDFILE"
