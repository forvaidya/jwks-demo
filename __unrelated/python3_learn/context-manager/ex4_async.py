# Async version: `async with` calls `await __aenter__()` and `await __aexit__()`.
# Use it when setup or cleanup has to await something (open a connection, close it).
import asyncio
import contextlib
from typing import Self

calls: list[str] = []


class Connection:
    async def __aenter__(self) -> Self:
        await asyncio.sleep(0.01)  # pretend: connecting
        calls.append("connected")
        return self

    async def __aexit__(self, exc_type, exc, tb) -> None:
        await asyncio.sleep(0.01)  # pretend: closing
        calls.append("closed")


@contextlib.asynccontextmanager
async def session():
    calls.append("session start")
    try:
        yield "session-1"
    finally:
        calls.append("session end")


async def main() -> None:
    async with Connection():
        calls.append("using connection")
    async with session() as s:
        calls.append(f"using {s}")


asyncio.run(main())
print(calls)
assert calls == ["connected", "using connection", "closed", "session start", "using session-1", "session end"]
