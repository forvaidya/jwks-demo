import asyncio
import time


async def routine(name: str, seconds: float, start: float) -> None:
    print(f"{name}: started, sleeping {seconds}s")
    await asyncio.sleep(seconds)
    print(f"{name}: done at {time.perf_counter() - start:.2f}s")


async def main() -> None:
    start = time.perf_counter()
    # All three run concurrently, so the total is the longest one (6s), not 2 + 4 + 6 = 12s.
    await asyncio.gather(
        routine("A", 2, start),
        routine("B", 4, start),
        routine("C", 6, start),
    )
    elapsed = time.perf_counter() - start
    print(f"total elapsed: {elapsed:.2f}s")
    assert 6 <= elapsed < 7, elapsed


if __name__ == "__main__":
    asyncio.run(main())
