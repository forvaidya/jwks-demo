"""WebSocket /ws/parts[?kind=motor|elec]: streams part-added events published by the data modules."""

import asyncio
import os
from typing import Annotated, Literal

import redis.asyncio as aioredis
from fastapi import APIRouter, Depends, Query, WebSocket, WebSocketDisconnect
from redis.asyncio.client import PubSub

import elec_data
import engine_data

r = aioredis.Redis.from_url(os.environ.get("REDIS_URL", "redis://localhost:6380/0"), decode_responses=True)
CHANNELS = {"motor": engine_data.CHANNEL, "elec": elec_data.CHANNEL}

router = APIRouter(tags=["events"])


async def subscription(
    kind: Annotated[Literal["motor", "elec"] | None, Query(description="Only this kind; omit for all")] = None,
):
    # yield dependency: subscribe before the socket is accepted, always unsubscribe after it closes
    pubsub = r.pubsub()
    await pubsub.subscribe(*([CHANNELS[kind]] if kind else CHANNELS.values()))
    try:
        yield pubsub
    finally:
        await pubsub.aclose()


@router.websocket("/ws/parts")
async def part_events(ws: WebSocket, pubsub: Annotated[PubSub, Depends(subscription)]):
    await ws.accept()

    async def forward():
        async for msg in pubsub.listen():
            if msg["type"] == "message":
                await ws.send_text(msg["data"])

    task = asyncio.create_task(forward())
    try:
        while True:  # client never sends; this only notices the disconnect
            await ws.receive_text()
    except WebSocketDisconnect:
        pass
    finally:
        task.cancel()
