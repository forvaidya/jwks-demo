"""Chat storage for the talker WebSocket. Async Redis, no FastAPI here.

redis-cli -p 6380 LRANGE talker:messages 0 -1   # every saved message
redis-cli -p 6380 DEL talker:messages           # clear the chat
"""

import json
import os
from datetime import UTC, datetime

import redis.asyncio as aioredis

r = aioredis.Redis.from_url(os.environ.get("REDIS_URL", "redis://localhost:6380/0"), decode_responses=True)
KEY = "talker:messages"  # list of message json, oldest first; boot never touches it, so chats survive restarts
CHANNEL = "talker:events"  # pub/sub: every new message, fanned out to all connected clients
MAX_KEPT = 1000  # ponytail: one global room capped at 1000 messages, add per-room keys if rooms are needed


async def save(name: str, text: str) -> str:
    msg = json.dumps({"name": name, "text": text, "ts": datetime.now(UTC).isoformat(timespec="seconds")})
    # transaction: a saved message is always also published, and the list never grows past MAX_KEPT
    await r.pipeline().rpush(KEY, msg).ltrim(KEY, -MAX_KEPT, -1).publish(CHANNEL, msg).execute()
    return msg


async def history(n: int = 50) -> list[str]:
    return await r.lrange(KEY, -n, -1)


if __name__ == "__main__":
    import asyncio

    async def check():
        before = await r.llen(KEY)
        msg = json.loads(await save("selftest", "hello"))
        assert msg["name"] == "selftest" and msg["text"] == "hello"
        assert json.loads((await history(1))[0]) == msg
        assert await r.llen(KEY) == min(before + 1, MAX_KEPT)
        await r.rpop(KEY)  # remove the self-test message again
        print("ok")

    asyncio.run(check())
