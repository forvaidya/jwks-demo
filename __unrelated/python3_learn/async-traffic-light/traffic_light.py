import asyncio
import itertools
import time
from collections import deque
from collections.abc import AsyncGenerator, Coroutine
from typing import Any

ids = itertools.count(1)  # only used to number tasks, so you can see new ones get created
clients = itertools.count(1)  # numbers SSE connections the same way
# Module globals: they live as long as the server process and are never reset.
current: str | None = None  # id of the lamp task that is on right now, e.g. "lamp:GREEN:3"
killed: list[str] = []  # every task id that was cancelled, oldest first
flipped_at = 0.0  # epoch seconds when the current lamp task was created
events: deque[str] = deque(maxlen=50)  # state transition log for the UI, newest first
# Strong refs: the loop only holds weak ones, so a task could be GC'd.
running: set[asyncio.Task[None]] = set()
# One queue per open SSE connection: notify() puts each new state in every queue.
subscribers: set[asyncio.Queue[dict[str, object]]] = set()
# One queue per open WebSocket: beat() puts each "I am alive" message in every queue.
listeners: set[asyncio.Queue[dict[str, object]]] = set()
HEARTBEAT = 10  # seconds between "I am alive" messages from a lamp task


def spawn(coro: Coroutine[Any, Any, None], name: str) -> asyncio.Task[None]:
    task = asyncio.create_task(coro, name=name)
    running.add(task)
    task.add_done_callback(running.discard)
    return task


def log(event: str, name: str) -> None:
    line = f"{time.strftime('%H:%M:%S')} {event:<10} {name}"
    print(line)
    events.appendleft(line)
    notify()


def notify() -> None:
    snapshot = state()
    for q in subscribers:
        q.put_nowait(snapshot)  # never blocks: the queue has no size limit


def live(prefix: str) -> list[asyncio.Task[Any]]:
    # Find our tasks by name prefix. all_tasks() skips finished ones.
    return [t for t in asyncio.all_tasks() if t.get_name().startswith(prefix)]


def beat(name: str) -> None:
    msg = {"alive": name, "at": time.time()}
    print(f"{time.strftime('%H:%M:%S')} {'alive':<10} {name}")
    for q in listeners:
        q.put_nowait(msg)


async def lamp(name: str) -> None:
    # Daemon: one task = one color being on. It only says "I am alive" until the button cancels it.
    try:
        while True:
            # cancel() raises CancelledError here, while the task sleeps.
            await asyncio.sleep(HEARTBEAT)
            beat(name)
    except asyncio.CancelledError:
        log("cancelled", name)
        killed.append(name)
        raise  # always re-raise, so the task is marked cancelled


def new_lamp(color: str) -> None:
    global current, flipped_at
    current = f"lamp:{color}:{next(ids)}"  # set at creation, so it's right even before the task first runs
    flipped_at = time.time()
    _ = spawn(lamp(current), current)
    log("created", current)


async def stop(prefix: str) -> None:
    tasks = live(prefix)
    for t in tasks:
        t.cancel()
    await asyncio.gather(*tasks, return_exceptions=True)  # wait until they have really stopped


def color() -> str:
    assert current, "start() must run first"
    return current.split(":")[1]


def start() -> None:
    new_lamp("GREEN")  # green by default


async def stop_all() -> None:
    await stop("lamp:")


def state() -> dict[str, object]:
    return {
        "color": color(),
        "current": current,
        "flipped_at": flipped_at,
        "killed": list(killed),  # a copy: each queued snapshot must not change later
        "events": list(events),
        "tasks": sorted(t.get_name() for t in live("lamp:")),
    }


async def updates() -> AsyncGenerator[dict[str, object]]:
    # Async generator: one per open browser tab. It waits on its queue and yields each new state.
    name = f"sse:{next(clients)}"
    q: asyncio.Queue[dict[str, object]] = asyncio.Queue()
    log("connected", name)  # before subscribing, so this tab doesn't get it twice
    subscribers.add(q)
    try:
        yield state()  # current state right away, so the page isn't blank
        while True:
            yield await q.get()  # sleeps here until notify() puts something in the queue
    finally:
        # Runs when the tab closes: the server cancels or closes this generator.
        subscribers.discard(q)
        log("closed", name)


async def toggle() -> dict[str, object]:
    # The only way the color changes: kill the old lamp task, create a new one for the other color.
    other = "RED" if color() == "GREEN" else "GREEN"
    await stop("lamp:")
    new_lamp(other)
    return state()


async def heartbeats() -> AsyncGenerator[dict[str, object]]:
    # Like updates(), but for one WebSocket: yields each "I am alive" message from the lamp task.
    q: asyncio.Queue[dict[str, object]] = asyncio.Queue()
    listeners.add(q)
    try:
        while True:
            yield await q.get()
    finally:
        listeners.discard(q)
