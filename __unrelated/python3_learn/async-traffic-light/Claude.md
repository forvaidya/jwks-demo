# To learn Async pattern

# app: a traffic light using fast api or any TUI to blink Green by default at random interval 0.5 sec to 2 sec; with step0f .5 and a toggle to turn this green. 

# learning objective  - able to control tasks ; task is running like a daemon

# Clarified goal (from discussion)

- The point is NOT to show green / red. The point is to CREATE and DELETE (cancel) async tasks,
  and every create / finish / cancel MUST show in the server logs.
- Do not keep the color in a global variable. The light's color is whichever task is alive
  (read from `asyncio.all_tasks()` by task name, e.g. `lamp:GREEN:3`).
- Each color change = the old task ends and a brand-new task is created (task number goes up).
- `cycle` is the daemon task: it keeps creating lamp tasks with a random 0.5-2s life (step 0.5).
- Toggle: cancel `cycle` (and its current lamp), create a solid-green lamp that runs until cancelled;
  toggle again cancels that and creates a new `cycle`.
- Server shutdown must cancel all our tasks cleanly (visible as `cancelled` in the log).

# Run

Install once (from `python3_learn`):

    venv/bin/pip install -r requirements.txt

Start (from `python3_learn/async-traffic-light`):

    ../venv/bin/uvicorn app:app --port 8000

Open http://localhost:8000 and watch the terminal for `created` / `finished` / `cancelled` lines.

Stop: press Ctrl-C in that terminal. Shutdown cancels all tasks (you'll see `cancelled` for the last lamp).
The `current` / `killed` globals reset on every restart.
