# To learn Async pattern

# app: a traffic light using fast api or any TUI to blink Green by default at random interval 0.5 sec to 2 sec; with step0f .5 and a toggle to turn this green. 

# learning objective  - able to control tasks ; task is running like a daemon

# Clarified goal (from discussion)

- The point is NOT to show green / red. The point is to CREATE and DELETE (cancel) async tasks,
  and every create / cancel MUST show in the server log and in the UI's state transition log.
- No server loop switching colors: the color changes ONLY when the user presses Toggle.
  Toggle cancels the current lamp task and creates a new one for the other color (task number goes up).
- Each lamp task is a daemon: every 10 s it says "I am alive" until it is cancelled (no blinking).
  The heartbeat goes to the page over a WebSocket (`/ws`); state changes still go over SSE.
- Green by default at start-up.
- Do not keep the color in a global variable. The color comes from the id of the current lamp task
  (e.g. `lamp:GREEN:3`); live tasks are found with `asyncio.all_tasks()` by task name.
- Two solid circles on a gray panel: the active one is solid red or green, the inactive one is white.
  Exactly one is colored at all times (no strobe, no glow).
- The page gets updates by SSE (`/events`): the server pushes every state change; no polling.
- `current` task id and the `killed` task id list are globals that last for the server's lifetime.
- Server shutdown must cancel the lamp task cleanly (visible as `cancelled` in the log).

# Run

Install once (from `python3_learn`):

    venv/bin/pip install -r requirements.txt

Start (from `python3_learn/async-traffic-light`):

    ../venv/bin/uvicorn app:app --port 11000 --timeout-graceful-shutdown 1

Open http://localhost:11000 and watch the terminal for `created` / `finished` / `cancelled` lines.

Stop: press Ctrl-C in that terminal. Shutdown cancels all tasks (you'll see `cancelled` for the last lamp).
Open SSE tabs never finish on their own; `--timeout-graceful-shutdown 1` makes Ctrl-C cancel them after 1s instead of hanging.
The `current` / `killed` globals reset on every restart.
