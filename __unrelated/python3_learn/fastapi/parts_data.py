"""Motor parts data + filter/fetch logic. Seeded into Redis on boot."""

import json
import os

import redis

r = redis.Redis.from_url(os.environ.get("REDIS_URL", "redis://localhost:6380/0"), decode_responses=True)
KEY = "parts"  # hash: id -> part json

# seed data, written to Redis by seed(); reads below go to Redis only
# "fits" links a part to the part it goes into (None = top level)
PARTS = [
    {"id": 1, "part_no": "ENG-1000", "name": "engine", "origin": "japan", "fits": None},
    {"id": 2, "part_no": "PST-2010", "name": "piston", "origin": "india", "fits": 1},
    {"id": 3, "part_no": "SPK-3020", "name": "spark-plug", "origin": "japan", "fits": 1},
    {"id": 4, "part_no": "ORG-4030", "name": "oring", "origin": "india", "fits": 2},
    {"id": 5, "part_no": "CRK-5040", "name": "crankshaft", "origin": "japan", "fits": 1},
    {"id": 6, "part_no": "VLV-6050", "name": "valve", "origin": "india", "fits": 1},
    {"id": 7, "part_no": "GSK-7060", "name": "gasket", "origin": "india", "fits": 1},
    {"id": 8, "part_no": "CAM-8070", "name": "camshaft", "origin": "japan", "fits": 1},
]


def seed() -> None:
    # transaction: readers never see a half-written hash
    r.pipeline().delete(KEY).hset(KEY, mapping={p["id"]: json.dumps(p) for p in PARTS}).execute()


def filter_parts(origin: str | None = None) -> list[dict]:
    # ponytail: filters in Python over HVALS, add a per-origin set index if the list grows large
    parts = sorted((json.loads(v) for v in r.hvals(KEY)), key=lambda p: p["id"])
    if origin is None:
        return parts
    return [p for p in parts if p["origin"] == origin.lower()]


def fetch_part(part_id: int) -> dict | None:
    v = r.hget(KEY, part_id)
    return json.loads(v) if v else None


if __name__ == "__main__":
    seed()
    assert filter_parts() == PARTS
    assert all(p["origin"] == "japan" for p in filter_parts("Japan"))
    assert len(filter_parts("japan")) + len(filter_parts("india")) == len(PARTS)
    assert filter_parts("mars") == []
    assert fetch_part(2)["name"] == "piston"
    assert fetch_part(99) is None
    print("ok")
