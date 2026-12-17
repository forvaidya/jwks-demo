# Cascade: task A has a timeout. If A fails (here: times out), task B is killed too.
# asyncio.TaskGroup is an async context manager that does exactly this:
# when one task in the group fails, its __aexit__ cancels all the others, then raises the error.
import asyncio
import time

events: list[str] = []


async def worker(name: str, seconds: float) -> None:
    events.append(f"{name} start")
    try:
        await asyncio.sleep(seconds)
        events.append(f"{name} done")
    except asyncio.CancelledError:
        events.append(f"{name} killed")
        raise


async def task_a(seconds: float) -> None:
    async with asyncio.timeout(0.3):  # A may take at most 0.3s
        await worker("A", seconds) #task awaits only 0.3 seconds ; if seconds > 0.3 it raise time out.
        # claude: approved, with two refinements. (1) The 0.3s clock starts on line 21 and covers everything
        # inside this async with (A only; B has no timeout). (2) The worker gets CancelledError; TimeoutError is raised
        # where the async with on line 21 exits, and goes to whoever awaits task_a.


async def run(a_seconds: float) -> None:
    try:
        async with asyncio.TaskGroup() as tg:
            tg.create_task(task_a(a_seconds)) #tasks a lasts max 0.3 sec.
            # claude: approved. At most ~0.3s (plus a few ms of scheduling); less if the work finishes sooner.
            tg.create_task(worker("B", 1))
        # leaving the block waits for every task in the group
        events.append("group: all done")
    except* TimeoutError:
        # except*: TaskGroup raises an ExceptionGroup, as several tasks could fail at once
        events.append("group: A timed out, so B was killed")
        #on time out (of task_a async func) only Time out err raised.
        # claude: partly right. Only TimeoutError is inside, because B's CancelledError is not counted as an
        # error (the group caused it). But it arrives wrapped in an ExceptionGroup, not as a bare
        # TimeoutError, so a plain `except TimeoutError:` would NOT catch it. Only except* unwraps it.


async def main() -> None:
    # 1. A is fast: no cascade, B runs to the end.
    await run(a_seconds=0.1)
    assert events[-1] == "group: all done"

    # 2. A is slow: A times out at 0.3s, and B (1s of work) is killed with it.
    events.clear()
    start = time.perf_counter()
    await run(a_seconds=2)
    assert time.perf_counter() - start < 0.6  # did not wait for B's 1s


asyncio.run(main())
print("\n".join(events))
assert events == [
    "A start",
    "B start",
    "A killed",
    "B killed",
    "group: A timed out, so B was killed",
]
