# Client: one receiver per server fills a queue; one poller drains it every 100 ms.
# Usage: python poll.py        (forever)
#        python poll.py 5      (run 5s, then check both events arrived; use 4+, duck is slow)
import asyncio
import json
import logging
import sys

from websockets.asyncio.client import connect

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(name)s %(message)s")
log = logging.getLogger("poll")

URLS = {"cat": "ws://localhost:14000", "duck": "ws://localhost:14001"}
POLL_SECONDS = 0.1

counts: dict[str, int] = {}


async def receive(name: str, url: str, inbox: asyncio.Queue) -> None:
    async with connect(url) as ws:
        logging.getLogger(name).info("connected to %s", url)
        async for raw in ws:  # each message is an await: other tasks run meanwhile
            await inbox.put(json.loads(raw))


def handle(msg: dict) -> None:
    # plain def: the atomic unit, no await inside, nothing can interleave
    counts[msg["event"]] = counts.get(msg["event"], 0) + 1
    log.info("%s #%d", msg["event"], msg["n"])  # only the new event; counts kept for the self-check


async def poll(inbox: asyncio.Queue) -> None:
    while True:
        batch = []
        while not inbox.empty():
            batch.append(inbox.get_nowait())
        for msg in batch:
            handle(msg)
        if not batch:
            log.debug("nothing new")
        await asyncio.sleep(POLL_SECONDS)  # the break: receivers get the loop back


async def main() -> None:
    inbox: asyncio.Queue = asyncio.Queue()
    async with asyncio.TaskGroup() as tg:
        for name, url in URLS.items():
            tg.create_task(receive(name, url, inbox))
        tg.create_task(poll(inbox))


async def main_for(seconds: float) -> None:
    try:
        async with asyncio.timeout(seconds):
            await main()
    except TimeoutError:
        pass


if __name__ == "__main__":
    if len(sys.argv) > 1:
        asyncio.run(main_for(float(sys.argv[1])))
        assert counts.get("on_meow", 0) > counts.get("on_quack", 0) > 0, counts
        print("ok:", counts)
    else:
        asyncio.run(main())
