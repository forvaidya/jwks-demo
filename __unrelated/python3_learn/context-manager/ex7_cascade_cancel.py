# Same cascade as ex6, without TaskGroup: if A times out, we cancel B ourselves with b.cancel().
# Explicit and easy to read, but it is one-way only: if B failed first, nothing would stop A.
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
    a = asyncio.create_task(task_a(a_seconds))
    b = asyncio.create_task(worker("B", 1))
    try:
        await a
    except TimeoutError:
        b.cancel()  # only a request: B stops at its current await
        await asyncio.gather(b, return_exceptions=True)  # wait until B has really stopped
        events.append("A timed out, so B was killed")
        return
    await b
    events.append("all done")


async def main() -> None:
    # 1. A is fast: no cascade, B runs to the end.
    await run(a_seconds=0.1)
    assert events == ["A start", "B start", "A done", "B done", "all done"]

    # 2. A is slow: A times out at 0.3s, and we cancel B (1s of work) ourselves.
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
    "A timed out, so B was killed",
]
