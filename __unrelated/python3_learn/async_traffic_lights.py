import asyncio
import itertools

# Seconds each color stays on.
DURATIONS = {"GREEN": 0.3, "YELLOW": 0.1, "RED": 0.4}


async def traffic_light(start: str, cycles: int):
    order = ["GREEN", "YELLOW", "RED"]
    i = order.index(start)
    colors = itertools.islice(itertools.cycle(order[i:] + order[:i]), cycles * 3)
    for color in colors:
        yield color
        await asyncio.sleep(DURATIONS[color])  # light stays on this color


async def run_light(name: str, start: str) -> None:
    # `async for` gets each color out of the async generator.
    async for color in traffic_light(start, cycles=2):
        print(f"{name:<11} {color}")


async def main() -> None:
    # Both lights run concurrently; while one sleeps, the event loop runs the other.
    await asyncio.gather(
        run_light("North-South", "GREEN"),
        run_light("East-West", "RED"),
    )


if __name__ == "__main__":
    asyncio.run(main())
