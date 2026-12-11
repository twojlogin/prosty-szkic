#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
PIDFILE=".run/irc-szkic.pid"
LOGFILE="logs/irc-szkic.log"
if [ -f "$PIDFILE" ]; then
  pid="$(cat "$PIDFILE")"
  if kill -0 "$pid" 2>/dev/null; then
    echo "[status] RUNNING pid=$pid log=$LOGFILE"
    exit 0
  fi
  echo "[status] STALE PID pid=$pid log=$LOGFILE"
  exit 0
fi
echo "[status] STOPPED log=$LOGFILE"
