# Context managers: learning path

Go through the files in order. Each one is small, runs on its own, and checks itself with `assert`.

    python3 ex1_enter_exit.py

If a file runs with no `AssertionError`, what it claims is true.

## 1. `ex1_enter_exit.py`: what `with` does

    with Door() as foobar:
        body

Python runs it as:

    mgr = Door()               # one instance, used for both calls
    foobar = mgr.__enter__()
    body
    mgr.__exit__(...)          # always, even if body raises

The key point: `as` gets what `__enter__` **returns**. Door returns `self`, so the body can call `foobar.greet()`.
Return something else (e.g. a string) and `foobar` is that string, with no `greet`.

## 2. `ex2_exceptions.py`: errors inside `with`

`__exit__(exc_type, exc, tb)` gets the error from the body, or `None, None, None` if there was no error.

| `__exit__` returns | What happens to the error |
|---|---|
| `True` | swallowed: code after the `with` keeps running |
| `False` / `None` | re-raised to the caller, after `__exit__` finishes |

Try this: change `swallow=True` to `False` in case 2 and watch it crash.

## 3. `ex3_decorator.py`: `@contextmanager`, the short way

A generator with one `yield` takes the place of a class:

| Generator part | Same as |
|---|---|
| code before `yield` | `__enter__` |
| the yielded value | what `as` gets |
| code after `yield` | `__exit__` |

Wrap the `yield` in `try/finally`, or the cleanup is skipped when the body raises.
Try this: remove the `try/finally` and see that `failing:` is never printed.

## 4. `ex4_async.py`: `async with`

The same idea for setup or cleanup that has to `await`: `__aenter__` / `__aexit__`, or `@asynccontextmanager`.
FastAPI's `lifespan` is an example: before `yield` = startup, after `yield` = shutdown.

## 5. `ex5_timeout.py`: a timeout that kills slow work

`Timeout(0.5)` is a hand-made `asyncio.timeout(0.5)`:

| Part | Does |
|---|---|
| `__aenter__` | starts a timer (`loop.call_later`) that will `cancel()` the current task |
| timer fires | the body gets `CancelledError` at its current `await`, so it stops |
| `__aexit__` | stops the timer; if the cancel was ours, raises `TimeoutError` instead |

This is the deliberate version of the "`__exit__` raises a new exception" trap from section 2.
It only works for async code: a task can be stopped only at an `await`.
A blocking call (`time.sleep`, heavy CPU work) can't be killed this way.
In real code, use `asyncio.timeout()`.

## 6. `ex6_cascade.py`: if A times out, kill B

`asyncio.TaskGroup` is an async context manager. When one task in the group fails, its `__aexit__`
cancels all the other tasks, waits for them, then raises the error inside an `ExceptionGroup`
(caught with `except*`).

    A start → B start → A killed (timeout 0.3s) → B killed (cascade) → group reports it

If A finishes in time, nothing is killed and B runs to the end.

`ex7_cascade_cancel.py` does the same without TaskGroup: `except TimeoutError: b.cancel()`, then
`await` B so it has really stopped. It is easier to read, but one-way only: if B failed first, A would keep running.

## 7. `ex7_exception_group.py`: several errors at once

`Bank.withdraw` runs every check and collects the failures (`BalanceException`, `SignatureException`).
If any fail, it raises `TxnCancelledException`, a subclass of `ExceptionGroup` holding all the reasons.

| Catch with | Gets |
|---|---|
| `except* BalanceException` | only the balance part; several `except*` blocks can all run |
| `except TxnCancelledException` | the whole group; loop over `.exceptions` |
| `except*` for some types only | the rest is re-raised automatically, still as a group |

## Check yourself

1. In `with open("f") as f:`, what does `f` come from?
2. `__exit__` returns `"yes"` (a non-empty string). Is the error swallowed? (Hint: truthy.)
3. Why does `ex3` need `finally`, when a class-based `__exit__` runs anyway?

## Next

A full example of a real context manager, built later.
