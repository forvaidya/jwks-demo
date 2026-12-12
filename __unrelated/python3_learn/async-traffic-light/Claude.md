# To learn Async pattern

# app: a traffic light using fast api or any TUI to blink Green by default at random interval 0.5 sec to 2 sec; with step0f .5 and a toggle to turn this green. 

# learning objective  - able to control tasks ; task is running like a daemon

# Clarified goal (from discussion)

- The point is NOT to show green / red. The point is to CREATE and DELETE (cancel) async tasks,
  and every create / cancel MUST show in the server log and in the UI's state transition log.
- No server loop switching colors: the color changes ONLY when the user presses Toggle.
  Toggle cancels the current lamp task and creates a new one for the other color (task number goes up).
- Each lamp task is a daemon: it runs until cancelled, flashing its box every 500ms (fixed).
- Green by default at start-up.
- Do not keep the color in a global variable. The color comes from the id of the current lamp task
  (e.g. `lamp:GREEN:3`); live tasks are found with `asyncio.all_tasks()` by task name.
- Two boxes on a gray panel: the active one flashes its color / white; the inactive one is always white.
  Never both colored. (Both are white during the flash's off phase; this was chosen.)
- `current` task id and the `killed` task id list are globals that last for the server's lifetime.
- Server shutdown must cancel the lamp task cleanly (visible as `cancelled` in the log).

# Run

Install once (from `python3_learn`):

    venv/bin/pip install -r requirements.txt

Start (from `python3_learn/async-traffic-light`):

    ../venv/bin/uvicorn app:app --port 11000

Open http://localhost:11000 and watch the terminal for `created` / `finished` / `cancelled` lines.

Stop: press Ctrl-C in that terminal. Shutdown cancels all tasks (you'll see `cancelled` for the last lamp).
The `current` / `killed` globals reset on every restart.
