import asyncio


async def stream_symbols(symbols: list[str]):
    for s in symbols:
        await asyncio.sleep(0.05)  # producer wait: fetching each item (0.05s)
        yield s


async def main() -> None:
    raw = ["nifty", "sensex"]

    # Getting items out of an async generator: it needs `async for` (a plain `for` won't work).
    #    `async for` awaits each item implicitly (await on __anext__), so no explicit await is needed.
    #    Add `await` in the body only if processing the item is async work too.
    async for sym in stream_symbols(raw):
        # No await here: the wait already happened in the generator (line 6).
        print("from async for:", sym)


if __name__ == "__main__":
    asyncio.run(main())
