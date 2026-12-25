"""Entry point. Run: python app.py  (docs at http://localhost:12000/docs)"""

import copy
from contextlib import asynccontextmanager

import uvicorn
from fastapi import FastAPI

import elec_data
import engine_data
from elec_api import router as elec_router
from engine_api import router as engine_router
from events_api import router as events_router
from talker_api import router as talker_router
from toggle_middleware import toggle_middleware


@asynccontextmanager
async def lifespan(app: FastAPI):
    # each dataset seeds its own Redis key on boot
    engine_data.seed()
    elec_data.seed()
    yield


app = FastAPI(title="learn-fastapi", lifespan=lifespan)
app.middleware("http")(toggle_middleware)
app.include_router(engine_router)
app.include_router(elec_router)
app.include_router(events_router)
app.include_router(talker_router)


def fill_origin_enums(node) -> None:
    # fields tagged x-origins-set get "enum" from that Redis set, so Swagger shows a dropdown
    if isinstance(node, list):
        for v in node:
            fill_origin_enums(v)
        return
    if not isinstance(node, dict):
        return
    branches = node.get("anyOf", [])
    if len(branches) == 2 and {"type": "null"} in branches:
        # optional field: Swagger only draws a dropdown for a plain string enum, not anyOf[string, null]
        tagged = next((b for b in branches if "x-origins-set" in b), None)
        if tagged:
            node.pop("anyOf")
            node.update(tagged)
    if key := node.get("x-origins-set"):
        node["enum"] = sorted(engine_data.r.smembers(key))  # any sync client works, both share one Redis
    for v in node.values():
        fill_origin_enums(v)


def openapi_with_live_origins() -> dict:
    # FastAPI caches the base schema; copy it per /openapi.json request so a /docs reload shows SADD/SREM changes
    schema = copy.deepcopy(FastAPI.openapi(app))
    fill_origin_enums(schema)
    return schema


app.openapi = openapi_with_live_origins


@app.get("/health")
def health():
    return {"status": "ok"}


if __name__ == "__main__":
    uvicorn.run(app, host="0.0.0.0", port=12000)
