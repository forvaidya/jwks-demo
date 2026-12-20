"""Entry point. Run: python app.py  (docs at http://localhost:12000/docs)"""
import uvicorn
from fastapi import FastAPI

from elec_api import router as elec_router
from parts_api import router as parts_router

app = FastAPI(title="learn-fastapi")
app.include_router(parts_router)
app.include_router(elec_router)


@app.get("/health")
def health():
    return {"status": "ok"}


if __name__ == "__main__":
    uvicorn.run(app, host="0.0.0.0", port=12000)
