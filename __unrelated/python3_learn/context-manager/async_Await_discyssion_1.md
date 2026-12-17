# Polling 2 WebSockets with asyncio: background loops and `asyncio.sleep`

## Code

```python
import asyncio
import json
import websockets

POLL_SECS = 300  # 5 min

async def poll(name, url):
    while True:                                   # daemon loop, runs forever
        try:
            async with websockets.connect(url) as ws:
                msg = await asyncio.wait_for(ws.recv(), timeout=10)
                print(name, json.loads(msg))      # do your work here
        except Exception as e:                    # one bad poll must not kill the daemon
            print(name, "error:", e)
        await asyncio.sleep(POLL_SECS)            # gives control back to the event loop

async def main():
    await asyncio.gather(                         # 2 independent loops, 1 thread
        poll("feed_a", "wss://example.com/feed_a"),
        poll("feed_b", "wss://example.com/feed_b"),
    )

if __name__ == "__main__":
    asyncio.run(main())
```

WebSockets push data to you, so "polling" here means: connect, take one message, close, wait.
If you need every message, keep one connection open and read with `async for msg in ws:` (no sleep).

## How `await` works

- **For the coroutine, `await` waits until completion.** The task doesn't move to the next line until the result is ready.
- **For the thread and event loop, `await` doesn't block.** While the task waits, it is suspended (set aside), and the event loop runs other tasks.
- **The switch happens when a task suspends, not when its awaited call completes.** Completion only marks the task ready to resume.
- **`await` alone doesn't guarantee a switch.** If the result is already available (for example, a buffered message), the call returns without suspending.
- **`await asyncio.sleep(0)`** forces one suspension, which lets other tasks run for a moment.

### Switch points in one poll
- `websockets.connect`: DNS lookup (run in a background thread), TCP handshake, TLS handshake, WebSocket upgrade. Each one suspends the task.
- `ws.recv()`: suspends while waiting for data.
- `asyncio.sleep(300)`: always suspends.

## With vs. without sleep

| | Both run? | Interval | Side effects |
|---|---|---|---|
| `await asyncio.sleep(300)` | yes, concurrently | 5 min each | none |
| no sleep | yes, concurrently | none, tight loop | rate limits, CPU burn, reconnect churn |
| `time.sleep(300)` | yes, one at a time | ~10 min | false timeouts, dropped sockets, slow shutdown |
| loop with no real `await` | **no, the other starves** | — | event loop frozen for good |

### No sleep
Network waits still let the two tasks take turns, so neither starves.
But each feed polls as fast as possible: hundreds of reconnects a minute, which risks rate limits or a ban.

### `time.sleep` (blocking)
It freezes the whole thread, so both tasks stop, not just the caller. The tasks end up running one at a time, taking turns:
- The real interval is ~10 min (your own sleep plus the other task's).
- `wait_for` timers run out while the loop is frozen, causing false `TimeoutError`s.
- The `websockets` keepalive ping (every 20s, with a 20s timeout) is missed, so the connection drops.
- Ctrl+C or a cancel waits until the blocking call returns.

Rule: never call blocking code (`time.sleep`, `requests`, heavy CPU work) inside a coroutine.
If you have to, use `await asyncio.to_thread(fn)`.

## The sleep is hygiene, and stress-free execution is the side effect
- Servers: one connect per feed every 5 min, so no rate-limit risk.
- Machine: ~0% CPU between polls.
- Event loop: idle most of the time, and shutdown is instant (sleep can be cancelled).
- Errors: a failing feed retries every 5 min instead of flooding the logs.

The sleep doesn't make the order of execution predictable. Interleaving still depends on network timing.
If you need a fixed order, use one loop that polls A then B, or share an `asyncio.Lock()` between the tasks.

## Gotchas

### Code after `asyncio.run(main())` doesn't run while the loops do
`asyncio.run` blocks until `main()` returns. With infinite loops, that's only on Ctrl+C or an uncaught exception.
For startup messages or extra work, put them inside `main()`:
```python
async def main():
    t = asyncio.gather(poll("a", URL_A), poll("b", URL_B))
    print("daemons started")   # runs right away
    await t
```

### Don't put the sleep in `finally`
On shutdown, the cancel raises `CancelledError`, which is a `BaseException` and not caught by `except Exception`.
In `finally`, the sleep still runs before the task exits, so shutdown takes up to 5 minutes.
Keep the sleep after `try/except`. `finally` is for cleanup only.
