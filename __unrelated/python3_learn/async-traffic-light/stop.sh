#!/usr/bin/env bash
# Stop the server on port 11000. SIGTERM = graceful: lifespan cancels the lamp task.
PORT=11000
# ponytail: finds the server by port, no pid file; stops whatever listens on 11000
pids=$(lsof -ti tcp:$PORT -sTCP:LISTEN) || { echo "not running"; exit 0; }
kill $pids
echo "stopped (pid $pids)"
