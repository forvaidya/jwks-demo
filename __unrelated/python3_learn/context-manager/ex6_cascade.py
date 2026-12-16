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
        await worker("A", seconds)


async def run(a_seconds: float) -> None:
    try:
        async with asyncio.TaskGroup() as tg:
            tg.create_task(task_a(a_seconds))
            tg.create_task(worker("B", 1))
        # leaving the block waits for every task in the group
        events.append("group: all done")
    except* TimeoutError:
        # except*: TaskGroup raises an ExceptionGroup, as several tasks could fail at once
        events.append("group: A timed out, so B was killed")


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
