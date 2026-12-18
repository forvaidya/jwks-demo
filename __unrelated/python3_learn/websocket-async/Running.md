# Running

Two providers (WebSocket servers) and one client that receives from both and polls every 100 ms.

| Provider | Port | Event | Interval |
|---|---|---|---|
| cat | 14000 | `on_meow` | 100–600 ms (fast) |
| duck | 14001 | `on_quack` | 2000–6000 ms (slow) |

## Start

From this folder, in three terminals:

```bash
# terminal 1: both servers
uv run --no-project --with-requirements ../requirements.txt python servers.py

# terminal 2: the client, forever (Ctrl-C to stop)
uv run --no-project --with-requirements ../requirements.txt python poll.py

# terminal 3: a second client for 8 seconds, then self-check
uv run --no-project --with-requirements ../requirements.txt python poll.py 8
```

Terminals 2 and 3 can run at the same time: each client gets its own connection and its own event stream.

Start the servers first. If they are not up, the client fails with `ConnectionRefusedError`.

## What to expect

Terminal 1 (servers):

```
20:05:21,670 cat listening on ws://localhost:14000
20:05:21,670 duck listening on ws://localhost:14001
20:05:23,685 cat client connected
20:05:23,685 duck client connected
...                                         (quiet while the client runs)
20:05:26,744 cat client left after 14 events
20:05:26,838 duck client left after 2 events
```

Terminal 2 (client):

```
20:05:23,685 cat connected to ws://localhost:14000
20:05:23,685 duck connected to ws://localhost:14001
20:05:23,890 poll on_meow #1  (total {'on_meow': 1})
20:05:24,094 poll on_meow #2  (total {'on_meow': 2})
...
20:05:25,412 poll on_quack #1  (total {'on_meow': 9, 'on_quack': 1})
...
ok: {'on_meow': 29, 'on_quack': 2}         (only with a seconds argument)
```

What to notice:

- Many meows for every quack: the slow duck does not hold up the cat.
- Log times step in ~100 ms: messages wait in the queue until the poller wakes.
- Several meows can share one timestamp: they arrived in the same 100 ms and were handled as one batch.
- With a seconds argument, the client stops itself and asserts `meow > quack > 0`. Use 7 or more: the duck's
  first quack can take up to 6 s.

## Try this

- Ctrl-C the servers while the client runs: they close cleanly, both `async for` loops end quietly, and the
  client keeps running: the poller loops forever on an empty queue.
- Kill the servers instead (`kill <pid>`, a crash): the connection breaks, `ConnectionClosedError` reaches the
  TaskGroup, and the client exits with the error.
- Set `POLL_SECONDS = 1` in `poll.py`: bigger batches, timestamps step in seconds.
- Run with `PYTHONASYNCIODEBUG=1`: no "took ... seconds" warnings means nothing blocks the loop.

## Stop

Ctrl-C in each terminal. If a server is left running in the background:

```bash
kill $(lsof -ti tcp:14000,14001 -sTCP:LISTEN)
```
