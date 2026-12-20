"""Kill switch for single-part routes, read from Redis on every request.

redis-cli -p 6380 HSET api:toggles motor disabled   # /motor-part/{id} -> 503
redis-cli -p 6380 HSET api:toggles elec disabled    # /elec-part/{id}  -> 503
redis-cli -p 6380 HDEL api:toggles motor            # back on (missing field = enabled)
"""

import os

import redis.asyncio as aioredis
from fastapi import Request
from fastapi.responses import JSONResponse

r = aioredis.Redis.from_url(os.environ.get("REDIS_URL", "redis://localhost:6380/0"), decode_responses=True)
KEY = "api:toggles"  # hash: api name -> enabled|disabled
GUARDED = {"/motor-part/": "motor", "/elec-part/": "elec"}  # path prefix -> toggle field


async def toggle_middleware(request: Request, call_next):
    name = next((n for prefix, n in GUARDED.items() if request.url.path.startswith(prefix)), None)
    # ponytail: only the exact value "disabled" turns an api off, anything else (or missing) stays enabled
    if name and await r.hget(KEY, name) == "disabled":
        return JSONResponse({"detail": f"{name} api disabled"}, status_code=503)
    return await call_next(request)
