"""WebSocket /ws/talker?name=alice: text chat. Each text frame is saved in Redis and sent to everyone.

wscat -c 'ws://localhost:12000/ws/talker?name=alice'   # then type lines
"""

import asyncio
import json
from typing import Annotated

from fastapi import APIRouter, Depends, Query, WebSocket, WebSocketDisconnect
from redis.asyncio.client import PubSub

from talker_data import CHANNEL, history, r, save

MAX_TEXT = 500

router = APIRouter(tags=["talker"])


async def subscription():
    # yield dependency: subscribed before history is sent, so no message falls between the two
    # ponytail: a message landing in that gap shows twice (history + live); dedupe by ts if it matters
    pubsub = r.pubsub()
    await pubsub.subscribe(CHANNEL)
    try:
        yield pubsub
    finally:
        await pubsub.aclose()


@router.websocket("/ws/talker")
async def talker(
    ws: WebSocket,
    name: Annotated[str, Query(min_length=1, max_length=20, pattern=r"^[\w-]+$", description="Your chat name")],
    pubsub: Annotated[PubSub, Depends(subscription)],
):
    await ws.accept()
    for msg in await history():
        await ws.send_text(msg)

    async def forward():
        async for msg in pubsub.listen():
            if msg["type"] == "message":
                await ws.send_text(msg["data"])

    task = asyncio.create_task(forward())
    try:
        while True:
            text = (await ws.receive_text()).strip()
            if not text:
                continue
            if len(text) > MAX_TEXT:  # only the sender is told; nothing is saved
                await ws.send_text(json.dumps({"error": f"message longer than {MAX_TEXT} characters"}))
                continue
            await save(name, text)  # sender gets it back through the channel, like everyone else
    except WebSocketDisconnect:
        pass
    finally:
        task.cancel()
