# A timeout as a context manager: if the body is still running after N seconds, it is killed.
# "Killed" = the task gets CancelledError at its current await; __aexit__ turns that into TimeoutError.
import asyncio
import time
from typing import Self

events: list[str] = []


class Timeout:
    # Hand-made version of the stdlib asyncio.timeout(), to show the __aenter__ / __aexit__ parts.
    def __init__(self, seconds: float) -> None:
        self.seconds = seconds
        self.fired = False

    async def __aenter__(self) -> Self:
        task = asyncio.current_task()
        assert task, "must be used inside a running task"
        self.task = task
        self.timer = asyncio.get_running_loop().call_later(self.seconds, self._fire)
        return self

    def _fire(self) -> None:
        self.fired = True
        self.task.cancel()  # CancelledError is raised inside the body, at its current await

    async def __aexit__(self, exc_type, exc, tb) -> None:
        self.timer.cancel()  # body ended in time: drop the pending timer
        if self.fired and exc_type is asyncio.CancelledError:
            self.task.uncancel()  # the cancel was ours, not from outside: undo its bookkeeping
            raise TimeoutError(f"took longer than {self.seconds}s") from exc
        # anything else (no error, other errors, a cancel from outside) passes through unchanged


async def work(name: str, seconds: float) -> None:
    events.append(f"{name} start")
    try:
        await asyncio.sleep(seconds)
        events.append(f"{name} done")
    except asyncio.CancelledError:
        events.append(f"{name} killed")  # cleanup point: close files, connections, ...
        raise  # always re-raise, or the timeout can't tell the task was stopped


async def main() -> None:
    # 1. Fast enough: finishes normally.
    async with Timeout(0.5):
        await work("fast", 0.1)

    # 2. Too slow: killed after 0.5s instead of running 2s.
    start = time.perf_counter()
    try:
        async with Timeout(0.5):
            await work("slow", 2)
    except TimeoutError as e:
        events.append(f"caller got TimeoutError: {e}")
    assert time.perf_counter() - start < 1

    # 3. Same thing with the stdlib (Python 3.11+): use this one in real code.
    try:
        async with asyncio.timeout(0.5):
            await work("stdlib", 2)
    except TimeoutError:
        events.append("caller got TimeoutError from asyncio.timeout")


asyncio.run(main())
print("\n".join(events))
assert events == [
    "fast start",
    "fast done",
    "slow start",
    "slow killed",
    "caller got TimeoutError: took longer than 0.5s",
    "stdlib start",
    "stdlib killed",
    "caller got TimeoutError from asyncio.timeout",
]
