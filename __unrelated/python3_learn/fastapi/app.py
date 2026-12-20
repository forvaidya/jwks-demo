"""Entry point. Run: python app.py  (docs at http://localhost:12000/docs)"""

from contextlib import asynccontextmanager

import uvicorn
from fastapi import FastAPI

import elec_data
import engine_data
from elec_api import router as elec_router
from engine_api import router as engine_router
from events_api import router as events_router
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


@app.get("/health")
def health():
    return {"status": "ok"}


if __name__ == "__main__":
    uvicorn.run(app, host="0.0.0.0", port=12000)
