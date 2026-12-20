"""FastAPI learning scaffold. Run: uvicorn app:app --reload  (docs at /docs)"""
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel

from parts_api import router as parts_router

app = FastAPI(title="learn-fastapi")
app.include_router(parts_router)


class Item(BaseModel):
    name: str
    price: float
    tags: list[str] = []


# ponytail: in-memory dict, swap for a DB when persistence matters
items: dict[int, Item] = {}


@app.get("/")
def root():
    return {"hello": "world"}


@app.get("/items")
def list_items(limit: int = 10):  # query param: /items?limit=5
    return dict(list(items.items())[:limit])


@app.get("/items/{item_id}")
def get_item(item_id: int):  # path param, auto-validated as int
    if item_id not in items:
        raise HTTPException(404, "item not found")
    return items[item_id]


@app.post("/items", status_code=201)
def create_item(item: Item):  # JSON body validated by pydantic
    item_id = len(items) + 1
    items[item_id] = item
    return {"id": item_id, **item.model_dump()}


@app.delete("/items/{item_id}", status_code=204)
def delete_item(item_id: int):
    if items.pop(item_id, None) is None:
        raise HTTPException(404, "item not found")


if __name__ == "__main__":
    from fastapi.testclient import TestClient

    c = TestClient(app)
    assert c.get("/").json() == {"hello": "world"}
    r = c.post("/items", json={"name": "pen", "price": 1.5})
    assert r.status_code == 201 and r.json()["id"] == 1
    assert c.get("/items/1").json()["name"] == "pen"
    assert c.post("/items", json={"name": "bad"}).status_code == 422
    assert c.delete("/items/1").status_code == 204
    assert c.get("/items/1").status_code == 404
    assert len(c.get("/parts").json()) == 8
    assert {p["origin"] for p in c.get("/parts?origin=japan").json()} == {"japan"}
    assert c.get("/parts/3").json()["name"] == "spark-plug"
    assert c.get("/parts/99").status_code == 404
    print("ok")
