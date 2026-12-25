# Talker: many-to-many text chat over a bidirectional WebSocket

**Main objective:** learn a *bidirectional* WebSocket in FastAPI. Every client both sends
and receives on the same connection, and every message reaches every connected client.

It runs inside the same microservice as the parts API: same `app.py`, same container
(`learn-api`, port 12000), same Redis (`learn-redis`, port 6380). There's no new service and
no new dependency.

## What it does

- `ws://localhost:12000/ws/talker?name=alice` opens a chat connection.
- On connect, the client first gets the **last 50 saved messages** (history), then live messages.
- Every text frame a client sends is **saved in Redis** and **published to everyone**, the sender included.
- Chats survive restarts, because boot never touches `talker:messages`.

```text
 alice (TUI)          bob (TUI)            carol (wscat)
    │  ▲                │  ▲                  │  ▲
send│  │recv        send│  │recv          send│  │recv
    ▼  │                ▼  │                  ▼  │
 ┌────────────────── learn-api :12000 ─────────────────────┐
 │  /ws/talker  one handler per connection, two jobs:      │
 │    • read loop:  receive_text() → save()                │
 │    • forward():  pubsub.listen() → send_text()          │
 └───────────┬─────────────────────────────▲───────────────┘
             │ RPUSH + LTRIM + PUBLISH     │ SUBSCRIBE
             ▼  (one transaction)          │
 ┌─────────── learn-redis :6380 ────────────────────────────┐
 │  talker:messages  list, last 1000 messages (history)     │
 │  talker:events    pub/sub channel (live fan-out)         │
 └──────────────────────────────────────────────────────────┘
```

## Files

| File | Role |
|---|---|
| `talker_data.py` | Redis only, no FastAPI: `save(name, text)` and `history(n)` |
| `talker_api.py` | the WebSocket route: history on join, then two concurrent jobs (read and forward) |
| `talker_tui.py` | terminal client: `curses` (stdlib) plus the `websockets` sync client |
| `app.py` | `app.include_router(talker_router)`, the only change needed to plug it into the service |

Message format, stored and sent the same way:

```json
{"name": "alice", "text": "hi bob", "ts": "2026-12-25T00:44:24+00:00"}
```

## Run it

From `__unrelated/python3_learn/fastapi`:

```bash
docker compose up -d --build     # build + start learn-api and learn-redis
curl localhost:12000/health      # {"status":"ok"}
```

`--build` is needed after code changes. Without it, `docker compose up -d` reuses the old image.
For a plain restart with no code change, use `docker compose restart`.

## Manual: how to test

### 1. Two TUI users (many-to-many)

Run each in its own terminal, from this folder, with the venv active:

```console
$ python talker_tui.py
who? mahesh
```

```console
$ python talker_tui.py
who? bob
```

- The TUI asks **`who?`**. Your answer tags every message you send, for example `01:03:43 mahesh: welcome`.
- To skip the question, pass the name: `python talker_tui.py mahesh`.
- Names follow the server's rule: 1 to 20 letters, digits, `_` or `-`. Anything else asks again.
- **A name is a tag, not an identity, like unix `wall`.** Start `mahesh` in two windows and both are the same `mahesh`. Nothing checks who is online, and each window's lines are tagged `mahesh` and shown bold in both.
- Type a line and press Enter. It appears on **every** screen.
- Esc or `/quit` leaves.
- Open another terminal and answer `who? carol`. Carol first sees the earlier messages (history), then live ones.

To connect to another host: `python talker_tui.py mahesh ws://HOST:12000`.

### 2. Raw clients (see the actual frames)

```bash
wscat -c 'ws://localhost:12000/ws/talker?name=dave'
```

Type lines into it. You'll see the JSON frames exactly as the server sends them.

Python, using the `websockets` package already in the venv:

```bash
python3 -c "
import asyncio, websockets
async def main():
    async with websockets.connect('ws://localhost:12000/ws/talker?name=erin') as ws:
        await ws.send('hello from python')
        while True: print(await ws.recv())
asyncio.run(main())"
```

### 3. What's in Redis

```bash
docker exec learn-redis redis-cli -p 6380 LRANGE talker:messages 0 -1    # saved history
docker exec learn-redis redis-cli -p 6380 SUBSCRIBE talker:events        # watch live traffic (Ctrl-C to stop)
docker exec learn-redis redis-cli -p 6380 PUBSUB NUMSUB talker:events    # connected clients (0 after all leave)
docker exec learn-redis redis-cli -p 6380 DEL talker:messages            # clear the chat
```

Inject a message without any client. Everyone connected sees it immediately, because they
are all subscribed to the channel:

```bash
docker exec learn-redis redis-cli -p 6380 PUBLISH talker:events '{"name":"redis","text":"hi from redis-cli","ts":"2026-12-25T00:00:00+00:00"}'
```

`PUBLISH` only fans out, so this message is **not** saved in history. Only `save()` does both.

### 4. Validation cases

| Try | Expected |
|---|---|
| `?name=` (empty), no `name`, or more than 20 characters | connection refused at the handshake (HTTP 403) |
| `?name=a%20b` (space) | refused, because the name must match `^[\w-]+$` |
| send a blank line | ignored, nothing saved |
| send more than 500 characters | `{"error": "message longer than 500 characters"}` to the **sender only**, nothing saved |
| restart: `docker compose restart` | history is still there after reconnecting |

### 5. Verified (2026-12-25, live stack)

- Alice and Bob both received each other's messages and their own.
- Carol, joining later, got both messages as history.
- Bad names were refused; the long-message error reached only the sender.
- Two real TUIs in pseudo-terminals exchanged messages and exited cleanly with `/quit` and Esc (exit code 0).
- `PUBSUB NUMSUB talker:events` returned 0 after everyone left.

## Technical takeaways: bidirectional WebSockets

### 1. One connection, two independent directions

HTTP is request → response. A WebSocket is a long-lived pipe, and each side can send at any
time. On the server, that means **two things must wait at the same time**:

| Job | Waits on | Code |
|---|---|---|
| read what this client types | `await ws.receive_text()` | the `while True` loop |
| push what anyone else says | `pubsub.listen()` on Redis | `forward()` |

If you `await` one, you're stuck in it and the other never runs. So one runs as a background
task:

```python
task = asyncio.create_task(forward())  # starts now; NOT awaited
try:
    while True:
        text = await ws.receive_text()  # meanwhile, read this client
        await save(name, text)
except WebSocketDisconnect:
    pass
finally:
    task.cancel()  # client left -> stop forwarding
```

Compare `/ws/parts` (`events_api.py`): that one is **server → client only**. Its read loop
exists just to notice the disconnect. In the talker, the read loop is real work.

### 2. Fan-out through Redis pub/sub, not a list of sockets in memory

The textbook chat keeps `connections: set[WebSocket]` and loops over it to broadcast. That
breaks as soon as there are two worker processes or two containers, because each has its own
set. Here every connection subscribes to `talker:events`, and a send is just a `PUBLISH`:

- works across processes and containers, since Redis is the shared hub;
- the sender receives its own message the same way as everyone else, with no special case;
- anything that can `PUBLISH` (redis-cli, another service) can talk into the chat.

### 3. Persistence and live delivery in one transaction

```python
await r.pipeline().rpush(KEY, msg).ltrim(KEY, -MAX_KEPT, -1).publish(CHANNEL, msg).execute()
```

The pipeline queues all three commands and `execute()` sends them as one `MULTI`/`EXEC`. A
message is never saved without being sent, or sent without being saved, and `LTRIM` caps
the history at 1000 messages.

### 4. Yield dependency = subscription lifetime = connection lifetime

```python
async def subscription():
    pubsub = r.pubsub()
    await pubsub.subscribe(CHANNEL)
    try:
        yield pubsub  # the whole WebSocket session runs here
    finally:
        await pubsub.aclose()  # always runs after disconnect
```

FastAPI runs the code before `yield` before the handler starts and the `finally` after it
ends, even on errors. That's how `NUMSUB` drops back to 0 when clients leave.

### 5. Order on join: subscribe, then history, then live

The dependency subscribes **before** the handler sends history. A message sent in that tiny
gap can arrive twice (once in history, once live), but it can never be lost. Duplicate beats
missing; dedupe by `ts` if it matters.

### 6. Validate at the handshake

`name: Annotated[str, Query(min_length=1, max_length=20, pattern=...)]` works on a WebSocket
exactly as on HTTP. An invalid name is refused **before** `accept()`, so a bad client never
gets a connection. Per-message rules (blank, too long) are checked in the read loop, because
they only exist after the connection is open.

### 7. No `asyncio.sleep` anywhere

Both loops await real input: the socket and Redis. They're suspended until something
arrives and use no CPU while idle. Sleep is for waiting on *time*; await is for waiting on
*events*.

### 8. HTTP middleware doesn't see WebSockets

`@app.middleware("http")` (the toggle) only gets `scope["type"] == "http"`. WebSocket
connections are `scope["type"] == "websocket"` and pass straight through it. Guarding a
WebSocket takes a dependency or pure ASGI middleware.

### 9. Client side: also two directions

`talker_tui.py` has the same problem from the other end: it must read the keyboard and the
socket at once. It uses a **thread + queue** instead of asyncio:

- a background thread blocks on `for raw in ws:` and puts frames in a `queue.Queue`;
- the curses loop waits for a key with `stdscr.timeout(100)`, drains the queue and redraws;
- `ws.send()` is called from the main thread. The `websockets` sync client allows one thread sending while another receives.

## Limits (deliberate, it's a learning demo)

- **One room for everyone.** Per-room keys (`talker:<room>:messages` and a channel per room) would add rooms.
- **No login.** Anyone can use any name.
- **History is capped** at the last 1000 messages, and new joiners get the last 50.
- **Rare duplicate on join**, see takeaway 5.
