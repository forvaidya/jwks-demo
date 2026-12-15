#!/usr/bin/env bash
# Start the traffic light server in the background with uv. Log: server.log
set -euo pipefail
cd "$(dirname "$0")"
PORT=11000

if lsof -ti tcp:$PORT -sTCP:LISTEN >/dev/null; then
  echo "already running on port $PORT"
  exit 1
fi

PYTHONUNBUFFERED=1 nohup uv run --no-project --with-requirements ../requirements.txt \
  uvicorn app:app --port $PORT --timeout-graceful-shutdown 1 >server.log 2>&1 &
echo "started: http://localhost:$PORT  (log: tail -f $PWD/server.log)"
