# Two WebSocket servers in one process: cat (fast, on_meow) and duck (slow, on_quack).
import asyncio
import json
import logging
import random
import time

from websockets.asyncio.server import ServerConnection, serve
from websockets.exceptions import ConnectionClosed

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(name)s %(message)s")

# name: (port, event, min ms, max ms)
SERVERS = {
    "cat": (14000, "on_meow", 100, 600),
    "duck": (14001, "on_quack", 2000, 6000),  # the slow one
}


def producer(name: str):
    _, event, lo, hi = SERVERS[name]
    log = logging.getLogger(name)

    async def handler(ws: ServerConnection) -> None:
        log.info("client connected")
        n = 0
        try:
            while True:
                await asyncio.sleep(random.randint(lo, hi) / 1000)
                n += 1
                await ws.send(json.dumps({"event": event, "n": n, "at": time.time()}))
        except ConnectionClosed:
            log.info("client left after %d events", n)

    return handler


async def run(name: str) -> None:
    port = SERVERS[name][0]
    async with serve(producer(name), "localhost", port) as server:
        logging.getLogger(name).info("listening on ws://localhost:%d", port)
        await server.serve_forever()


async def main() -> None:
    async with asyncio.TaskGroup() as tg:
        for name in SERVERS:
            tg.create_task(run(name))


if __name__ == "__main__":
    asyncio.run(main())
