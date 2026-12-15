# Async traffic light

A FastAPI demo for learning asyncio tasks: each lamp color is a daemon task.
Toggle cancels the current task and creates a new one; every create / cancel shows in the log and the page.

## Run

Needs [uv](https://docs.astral.sh/uv/). It installs the packages from `../requirements.txt` on first start.

    ./start.sh    # starts in the background on http://localhost:11000
    ./stop.sh     # graceful stop: the lamp task is cancelled cleanly

Watch the log:

    tail -f server.log

Open http://localhost:11000 and press **Toggle RED / GREEN**.
After a restart, reload the page (the WebSocket does not reconnect by itself).

## Endpoints

| Endpoint       | Used by       | What                                   |
|----------------|---------------|----------------------------------------|
| `GET /`        | browser       | the page                               |
| `POST /toggle` | button        | cancel current lamp, create the other  |
| `GET /events`  | page (SSE)    | pushes every state change              |
| `WS /ws`       | page          | "I am alive" heartbeat every 10 s      |
| `GET /state`   | curl          | current state as JSON                  |
| `GET /killed`  | curl          | cancelled task ids                     |

## Files

- `app.py` — FastAPI app, lifespan (start / stop the lamp task), routes, HTML page
- `traffic_light.py` — lamp tasks, toggle, SSE / WebSocket queues
- `three_routines.py` — standalone demo of three concurrent routines
# more
