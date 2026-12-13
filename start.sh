#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
mkdir -p .run logs

PIDFILE=".run/irc-szkic.pid"
LOGFILE="logs/irc-szkic.log"

# prosta rotacja logu (max ~1MB)
if [ -f "$LOGFILE" ] && [ "$(wc -c < "$LOGFILE")" -gt 1048576 ]; then
  mv "$LOGFILE" "$LOGFILE.1"
fi

if [ -f "$PIDFILE" ]; then
  if kill -0 "$(cat "$PIDFILE")" 2>/dev/null; then
    echo "[start] Już działa (pid=$(cat "$PIDFILE"))."
    echo "[start] Ostatnie logi:"
    tail -n 10 "$LOGFILE" 2>/dev/null || true
    exit 0
  else
    echo "[start] Usuwam stary PID file."
    rm -f "$PIDFILE"
  fi
fi

if [ -d ".venv" ]; then source .venv/bin/activate; fi
if [ -f ".env" ]; then
  set -a
  set +e
  . ./.env
  rc=$?
  set -e
  set +a
  if [ $rc -ne 0 ]; then
    echo "[start] Błąd: .env ma złą składnię (sprawdź cudzysłowy/spacje)." >&2
    exit 1
  fi
fi

echo "[start] Uruchamiam irc-szkic..."
nohup python3 main.py "$@" >>"$LOGFILE" 2>&1 &
echo $! > "$PIDFILE"
echo "[start] PID=$(cat "$PIDFILE") log=$LOGFILE"
sleep 3
echo "[start] Ostatnie logi:"
tail -n 20 "$LOGFILE" 2>/dev/null || true
