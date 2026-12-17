# asyncio: reusable notes

Runnable examples: `async_gen.py`, `async-traffic-light/`, `context-manager/ex1`–`ex7`.

## Contents

1. Mental model
2. Cheat sheet
3. Rules
4. What `await` does
5. Sleeping
6. Blocking code
7. Endless loops and atomic units
8. Generators
9. Context managers
10. Cancellation
11. Timeouts and groups
12. ExceptionGroup
13. Gotchas
14. Review checklist
15. Further reading

## 1. Mental model

- **One thread, one event loop, many tasks.** Only one task runs at a time.
- **Tasks take turns only at an `await` that really waits.** It pauses this task, and the loop runs another.
  No waiting `await` means no switching: the task holds the loop until it finishes.
- **Good for waiting (I/O), not for computing (CPU).** Heavy CPU work blocks every task.
- **Code between two `await`s is atomic.** No other task can run in between, so no lock is needed there.
- **Tree shape:** results and errors go **up** to the parent; cancellation goes **down** to the children
  (`TaskGroup`; Go `context` works the same way; Unix `fork` does not cascade).

## 2. Cheat sheet

| I want to… | Write |
|---|---|
| start async code from a normal script | `asyncio.run(main())`, once, at the entry point |
| run a coroutine and wait for its result | `result = await coro()` (same task) |
| start it in the background | `t = asyncio.create_task(coro())` (new task); **keep a reference to `t`** |
| run several and wait for all | `async with asyncio.TaskGroup() as tg: tg.create_task(...)` |
| give up after N seconds | `async with asyncio.timeout(n):` → `TimeoutError` |
| stop a task | `t.cancel()`, then `await` it (it has not stopped yet) |
| wait N seconds without blocking others | `await asyncio.sleep(n)` |
| give other tasks a turn in a long loop | `await asyncio.sleep(0)` |
| pass items between tasks | `q = asyncio.Queue()`; `await q.put(x)` / `x = await q.get()` |
| wake a task when something happens | `ev = asyncio.Event()`; `await ev.wait()` / `ev.set()` |
| protect a unit that must contain an `await` | `async with asyncio.Lock():` |
| run a blocking call without freezing the loop | `await asyncio.to_thread(blocking_fn, arg)` |
| produce items lazily | `async def` + `yield`, read with `async for` |
| set up and clean up around async work | `async with` + `@asynccontextmanager` |

## 3. Rules

1. `async def f()` defines a coroutine function. Calling `f()` **runs nothing**: it only makes a coroutine object.
   `await f()` or `create_task(f())` runs it.
2. `await` only works inside `async def`. At the top level (even under `if __name__ == "__main__":`)
   it is a `SyntaxError`. Exceptions: the `python3 -m asyncio` REPL and Jupyter.
3. `asyncio.run(main())` is the bridge from sync code: call it once. Servers (uvicorn) do it for you.
4. An `async def` doesn't need an `await`, but without one it behaves like sync code and never lets other tasks run.
5. `async` pairs with `await`, `async for` and `async with`, each only inside `async def`.
6. `async`/`await` are language keywords; `asyncio` is one library built on them (trio and anyio are others).

## 4. What `await` does

`await` **pauses the current task** until the thing after it is ready. It never starts a new task.
It always needs something to wait for: a bare `await` is a `SyntaxError`.

| You write | The awaited thing | The current task |
|---|---|---|
| `await coro()` | runs **inside the current task**, like a function call | pauses only where `coro` itself waits |
| `await task` | already running on its own | pauses until that task finishes |
| `await asyncio.sleep(1)` | a timer starts | pauses 1s |
| `await` on something already ready | nothing to wait for | continues at once, no switch |

Only `create_task` / `tg.create_task` starts a new task. A task created that way begins at the current task's next waiting `await`.

Who does what at `await asyncio.sleep(1)`:

1. `asyncio.sleep(1)` asks the loop: "wake this task in 1s".
2. `await` pauses the task and gives control to the event loop.
3. The **event loop** runs other ready tasks meanwhile.
4. When the timer is up, the loop resumes the task on the next line.

`await q.get()` works the same way; the wake-up condition is "an item arrived" instead of a timer.

## 5. Sleeping

| Call | Delay | Other tasks run meanwhile | Use |
|---|---|---|---|
| `time.sleep(n)` | yes | **no**: freezes the whole loop | **never** in async code; only plain sync scripts |
| `await asyncio.sleep(n)` | yes | yes | real intervals, pacing, retry back-off, demos |
| `await asyncio.sleep(0)` | no | yes (just gives up the turn) | inside long busy loops, every N iterations |

### What if a task has no `asyncio.sleep`, or no `await` at all?

| What | With `await asyncio.sleep(...)` | No `sleep`, but other real `await`s | **No `await` at all** |
|---|---|---|---|
| other tasks get a turn | yes, at the sleep | yes, at each real wait | **no, not until this task finishes** |
| output of two tasks | interleaved | interleaved | one after another |
| can be cancelled / timed out | yes | yes | **no**: there's nowhere for `CancelledError` to arrive |
| other tasks' timers | on time | on time | **late** |
| web server | responsive | responsive | **frozen** |
| endless `while True:` | a fine daemon | fine | **whole program hangs**, even shutdown |
| behaves like | async code | async code | **a blocking call** |

Rule: `asyncio.sleep` isn't required, but **some waiting `await` is**.

### Where `asyncio.sleep` is the wrong choice

| Where | Problem | Instead |
|---|---|---|
| between X and Y of an atomic unit | other tasks see half-updated state | no `await` inside the unit (section 7) |
| between a check and the action | race: the state changed after the check | no `await` between them, or `asyncio.Lock` |
| while holding a lock / an open DB transaction | everyone else waits; conflicts, timeouts | release or commit first, then sleep |
| "sleep long enough for the other task" | a timing guess that fails under load | `await task` / `event.wait()` / `q.get()` |
| in cleanup after a cancel | can be interrupted again, delays shutdown | keep cleanup fast and in memory |
| `sleep(0)` on every pass of a tight loop | event-loop overhead on every pass | every N iterations |
| polling `while not ready: await asyncio.sleep(0.1)` | wasted wake-ups, added delay | `await event.wait()` |
| several endless loops with `sleep(0)` and nothing to wait for | 100% CPU while idle | wait on real input, or `sleep(n)` |
| inside a request handler | slower responses | no sleep, or `create_task` for background work |

Periodic polling: `poll(); await asyncio.sleep(300)` runs every 5 min **plus** the processing time (drift).
That is usually fine. For a fixed schedule, sleep until a deadline:
`next_run += 300; await asyncio.sleep(max(0, next_run - loop.time()))`.

Timing: `time.perf_counter()` for durations (only the difference between two calls means anything);
`time.time()` for the current date and time.

## 6. Blocking code

To the event loop, a blocking call and CPU work without `await` look the same: the loop is frozen.

| Kind | Example | Fix |
|---|---|---|
| blocking wait with an async version | `time.sleep`, `requests.get` | `asyncio.sleep`, an async client (e.g. `httpx.AsyncClient`) |
| blocking call with no async version | a sync library call | `await asyncio.to_thread(fn, arg)` |
| CPU loop you control | big `for` loop | `await asyncio.sleep(0)` every N iterations |
| heavy CPU work | number crunching | a separate process (`concurrent.futures.ProcessPoolExecutor`) |

Two minutes of work with no waiting `await` = two minutes where every other task is stuck,
and `cancel()` / `asyncio.timeout` can't stop it until it finishes or fails.

## 7. Endless loops and atomic units

Pattern: several long-running roles, each an endless loop, run together.

```python
def apply_update(item):          # the atomic unit: a plain def, so await is impossible in here
    do_x(item)
    do_y(item)

async def role_1():
    while True:
        item = await q.get()     # the break: waits for input (first statement)
        apply_update(item)

async def role_2():
    while True:
        poll()
        await asyncio.sleep(300) # the break: a real interval (last statement)

async def main():
    async with asyncio.TaskGroup() as tg:   # all run together; if one crashes, the others are cancelled
        tg.create_task(role_1())
        tg.create_task(role_2())
```

Rules:

1. **Every pass through an endless loop must reach one waiting `await`** (the break). Without it the program hangs.
2. **The break goes at the edge of the unit, never inside it**: usually the first statement (`await q.get()`)
   or the last (`await asyncio.sleep(n)`). One break per iteration is enough.
3. **The unit is plain code and plain `def` functions only**: no `await`, no calls to `async def`,
   no `async with` / `async for`. Making it a plain `def` lets Python enforce this (`await` there is a `SyntaxError`).
   An `async def` that "happens never to wait" is fragile: a later edit silently breaks atomicity.
4. **Keep the unit fast.** It is atomic because it blocks everyone else while it runs.
5. **The break is also the only cancellation point**, so a cancel or shutdown always lands between units,
   never between X and Y.
6. **Prefer a real wait** (`q.get()`, `event.wait()`, a socket) over `sleep(0)`, so idle loops cost no CPU.
7. **If an `await` is unavoidable inside the unit** (I/O between X and Y): `async with asyncio.Lock():` around it,
   and design for cancellation at that `await` (do the I/O first, then the in-memory changes with no `await`).
   The lock only stops tasks that take the same lock.
8. Atomic inside your program does not mean atomic on a remote system: a second request can still fail.

What the break does:

| Job | Meaning |
|---|---|
| lets other tasks run | the loop gets control back |
| cancellation point | `cancel()` / timeouts take effect here, between units |
| sets the pace | `sleep(0)` = give up the turn; `sleep(n)` = at most once per `n` seconds |

A `sleep` at the end of a function that returns is pointless: finishing already gives control back.

## 8. Generators

```python
async def stream(items):
    for x in items:
        await asyncio.sleep(0.05)   # the wait: other tasks run here
        yield x                     # hand x to the consumer and pause

async for x in stream(data):        # = x = await it.__anext__() until StopAsyncIteration
    print(x)
```

- `yield` gives control to the **consumer** (same task); `await` gives control to the **event loop** (other tasks).
- `next(gen)` runs to the next `yield` and returns its value, or raises `StopIteration` at the end.
- `async for` has a built-in `await`; a plain `for` on an async generator is a `TypeError`.

## 9. Context managers

```python
with m as v:          # mgr = m; v = mgr.__enter__()
    body              # body
                      # mgr.__exit__(exc_type, exc, tb), always, even if body raises
```

| Piece | Rule |
|---|---|
| `as v` | gets what `__enter__` **returns**; return `self` (typed `-> Self`) to use the object |
| `__exit__` args | `(None, None, None)` on success, otherwise the error's type, value, traceback |
| `__exit__` returns | truthy = swallow the error; `None`/`False` = let it through |
| `__enter__` raises | `__exit__` is **not** called |
| `__exit__` raises | its error replaces the body's error |

`with open(f) as fh:` closes the file in `__exit__`. `open` is a function that returns a file object; that object has the methods.

Generator form: code before `yield` = enter, the yielded value = `as`, after `yield` = exit.

```python
@contextlib.contextmanager           # or @asynccontextmanager with async def / async with
def timer(label):
    result = {}
    start = time.perf_counter()      # setup = __enter__
    try:
        yield result                 # exactly one yield: the with body runs here
    finally:                         # = __exit__; without finally an error in the body skips cleanup
        result["elapsed"] = time.perf_counter() - start
```

- `__enter__` calls `next(gen)` (runs to `yield`); `__exit__` calls `next(gen)` again, or `gen.throw(err)` on error.
- A second `yield` → `RuntimeError: generator didn't stop`.
- The yielded object can be filled in on exit; the caller reads it after the block (`t["elapsed"]`).

Async form: `async with`, `__aenter__` / `__aexit__`. Examples: FastAPI `lifespan`, `asyncio.timeout`,
`TaskGroup`, `asyncio.Lock`.

## 10. Cancellation

```python
async def worker():
    try:
        await asyncio.sleep(10)
    except asyncio.CancelledError:
        cleanup()                    # close files, connections, ...
        raise                        # always re-raise
```

- `t.cancel()` is a **request**. `CancelledError` is raised inside the task at its current `await`;
  that is how the task is "notified".
- After `t.cancel()`, `await t` (or `await asyncio.gather(t, return_exceptions=True)`) so it has really stopped.
- `CancelledError` is a `BaseException`, so `except Exception:` does not swallow it by accident.
- Code that never `await`s (a CPU loop, `time.sleep`) **cannot** be cancelled.
- A bare `raise` re-raises the exception currently being handled. It only works inside `except`.

## 11. Timeouts and groups

```python
async with asyncio.timeout(0.3):                 # cancels the body at 0.3s, raises TimeoutError
    await slow()

try:
    async with asyncio.TaskGroup() as tg:        # all succeed, or all stop
        tg.create_task(a())
        tg.create_task(b())
except* TimeoutError:                            # errors arrive inside an ExceptionGroup
    ...
```

- The timeout covers **everything inside its `async with`**, not each line separately, and only that block.
- The timeout itself cancels the task; `TimeoutError` is created in its `__aexit__`. The worker sees `CancelledError`.
- `TaskGroup` cancels the others when **any** exception escapes a task (not only `TimeoutError`).
  A task that catches its own error ends normally: no cascade.
- By the time `except*` runs, every task in the group has already stopped. It only reports.

| Tool | When one task fails |
|---|---|
| `TaskGroup` | cancels the others, waits for them, raises `ExceptionGroup` with every error |
| `asyncio.wait(..., return_when=FIRST_EXCEPTION)` | returns early; **you** cancel the pending ones |
| manual `try: await a` / `except: b.cancel()` | explicit and readable, but one-way only |
| `asyncio.gather` | passes on the first error, but **the others keep running** |

## 12. ExceptionGroup

- One `raise` = one exception object. To report several failures, put them **inside one** `ExceptionGroup`:
  collect them in a list, then `raise ExceptionGroup("msg", errors)`. Creating an exception doesn't raise it.
- `ExceptionGroup` is a subclass of `Exception`; subclass it for a result that carries its reasons
  (e.g. `TxnCancelled(ExceptionGroup)`; override `derive()` to keep the type after `except*` splits it).
- Not async-only. Common sources: `TaskGroup`, validators that collect every error.

| Clause | Against `ExceptionGroup([A, B])` |
|---|---|
| `except A:` | **no match**: the group isn't an `A` |
| `except ExceptionGroup as g:` / `except Exception:` | the whole group; loop over `g.exceptions` |
| `except* A:` | the `A` part; several `except*` clauses can all run; leftovers are re-raised |

Plain `except`: one ordinary exception, the first matching clause runs. `except*`: a group, every matching clause runs.
You can't mix `except` and `except*` in one `try`, and a bare `except*:` isn't allowed.

## 13. Gotchas

| Symptom | Cause | Fix |
|---|---|---|
| `RuntimeWarning: coroutine ... was never awaited` | called `f()` without `await` | `await f()` or `create_task(f())` |
| every task freezes for seconds | blocking call (`time.sleep`, `requests`, heavy CPU) | `asyncio.sleep`, an async library, or `asyncio.to_thread` |
| tasks run one after another, not interleaved | no `await` inside the loop | await real I/O, or `await asyncio.sleep(0)` |
| program hangs, even on Ctrl-C | endless loop with no waiting `await` | one break per iteration |
| half-updated state seen by another task | an `await` inside an atomic unit | move the `await` to the edge of the unit |
| CPU at 100% while idle | loops spinning on `sleep(0)` | wait on real input, or `sleep(n)` |
| background task silently disappears | no reference kept; the loop only holds weak ones | store tasks in a set, discard them when done |
| task ignores `cancel()` | it catches `CancelledError` without re-raising | always `raise` after cleanup |
| `except TimeoutError` misses a TaskGroup error | it's wrapped in an `ExceptionGroup` | `except* TimeoutError` |
| other tasks keep running after one fails | used `gather` | `TaskGroup` |
| `@contextmanager` cleanup skipped on error | no `try/finally` around `yield` | add `try/finally` |
| `RuntimeError: generator didn't stop` | more than one `yield` in `@contextmanager` | exactly one `yield` |
| `print` output missing from a log file | stdout is buffered when redirected | `PYTHONUNBUFFERED=1` or `print(..., flush=True)` |

## 14. Review checklist

When reading async code, check:

- [ ] No `time.sleep`, `requests`, or other blocking calls inside `async def` (or they go through `to_thread`).
- [ ] Every endless loop reaches a waiting `await` on every pass.
- [ ] No `await` in the middle of a unit that must be atomic; ideally the unit is a plain `def`.
- [ ] Every `create_task` result is kept (a set, or a `TaskGroup`).
- [ ] `except CancelledError` blocks re-raise.
- [ ] After `cancel()`, the task is awaited.
- [ ] Groups of tasks that must stop together use `TaskGroup`, not `gather`.
- [ ] `TaskGroup` errors are handled with `except*`.
- [ ] `@contextmanager` functions have exactly one `yield`, inside `try/finally`.
- [ ] No polling with `sleep` where a `Queue` or `Event` would do.

## 15. Further reading

- asyncio tasks, `TaskGroup`, `timeout`: https://docs.python.org/3/library/asyncio-task.html
- asyncio synchronisation (`Lock`, `Event`): https://docs.python.org/3/library/asyncio-sync.html
- asyncio queues: https://docs.python.org/3/library/asyncio-queue.html
- `contextlib`: https://docs.python.org/3/library/contextlib.html
- Exception groups: https://docs.python.org/3/library/exceptions.html#exception-groups
- Tutorial on `except*`: https://docs.python.org/3/tutorial/errors.html#raising-and-handling-multiple-unrelated-exceptions
- PEP 654 (ExceptionGroup design): https://peps.python.org/pep-0654/
