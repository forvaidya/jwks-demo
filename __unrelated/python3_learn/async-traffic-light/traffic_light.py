import asyncio
import itertools
import random

INTERVALS = (0.5, 1.0, 1.5, 2.0)  # 0.5s to 2s, step 0.5
ids = itertools.count(1)  # only used to number tasks, so you can see new ones get created
# Module globals: they live as long as the server process and are never reset.
current: str | None = None  # id of the lamp task that is on right now
killed: list[str] = []  # every task id that was cancelled, oldest first
running: set[asyncio.Task] = set()  # strong refs: the loop only holds weak ones, so a task could be GC'd


def spawn(coro, name: str) -> asyncio.Task:
    task = asyncio.create_task(coro, name=name)
    running.add(task)
    task.add_done_callback(running.discard)
    return task


def log(event: str, name: str) -> None:
    print(f"{event:<10}", name)


def live(prefix: str) -> list[asyncio.Task]:
    # No color variable: the light IS whichever task is alive. all_tasks() skips finished ones.
    return [t for t in asyncio.all_tasks() if t.get_name().startswith(prefix)]


async def lamp(seconds: float | None) -> None:
    # One task = one color being on. It ends by itself after `seconds`, or runs until cancelled.
    global current
    name = asyncio.current_task().get_name()
    log("created", name)
    try:
        await (asyncio.sleep(seconds) if seconds else asyncio.Future())  # Future() = wait forever
        log("finished", name)
    except asyncio.CancelledError:
        log("cancelled", name)
        killed.append(name)
        raise  # always re-raise, so the task is marked cancelled
    finally:
        if current == name:  # a newer lamp may already have taken over
            current = None


async def cycle() -> None:
    # Daemon: every color change terminates the old lamp task and creates a new one.
    for color in itertools.cycle(("GREEN", "RED")):
        # Awaiting the lamp means cancelling cycle() also cancels the lamp it's waiting on.
        await new_lamp(random.choice(INTERVALS), f"lamp:{color}:{next(ids)}")


def new_lamp(seconds: float | None, name: str) -> asyncio.Task:
    global current
    current = name  # set at creation, so it's right even before the task first runs
    return spawn(lamp(seconds), name)


def start_cycle() -> None:
    spawn(cycle(), "cycle")


def start_solid_green() -> None:
    new_lamp(None, f"lamp:GREEN:{next(ids)}:solid")


async def stop(prefix: str) -> None:
    tasks = live(prefix)
    for t in tasks:
        t.cancel()
    await asyncio.gather(*tasks, return_exceptions=True)  # wait until they have really stopped


async def stop_all() -> None:
    await stop("cycle")
    await stop("lamp:")


def state() -> dict:
    lamps = live("lamp:")
    return {
        "color": lamps[0].get_name().split(":")[1] if lamps else None,
        "current": current,
        "killed": killed,
        "tasks": sorted(t.get_name() for t in lamps + live("cycle")),
    }


async def toggle() -> dict:
    if live("cycle"):
        await stop("cycle")  # also cancels its current lamp task
        start_solid_green()
    else:
        await stop("lamp:")
        start_cycle()
    await asyncio.sleep(0)  # yield once so a new cycle() gets to create its first lamp
    return state()
