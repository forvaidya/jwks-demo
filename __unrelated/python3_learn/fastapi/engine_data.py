"""Motor parts data + filter/fetch logic. Seeded into Redis on boot."""

import json
import os

import redis

r = redis.Redis.from_url(os.environ.get("REDIS_URL", "redis://localhost:6380/0"), decode_responses=True)
KEY = "parts"  # hash: id -> part json
LAST_ID = "parts:last_id"  # counter, INCRBY hands out new ids
CHANNEL = "parts:events"  # pub/sub: one part-added event per new part
ORIGINS = "parts:origins"  # set of allowed origins; external tools (ERP/CMS) SADD approved ones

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
    pipe = r.pipeline().delete(KEY).hset(KEY, mapping={p["id"]: json.dumps(p) for p in PARTS})
    pipe.set(LAST_ID, max(p["id"] for p in PARTS))
    pipe.sadd(ORIGINS, *{p["origin"] for p in PARTS})  # add only, never wipe externally approved origins
    pipe.execute()


def is_known_origin(origin: str) -> bool:
    return bool(r.sismember(ORIGINS, origin))  # read per request, so SADD/SREM apply instantly


def add_parts(new: list[dict]) -> list[dict]:
    last = r.incrby(LAST_ID, len(new))  # atomic: concurrent adds never share an id
    parts = [{"id": last - len(new) + i, **p} for i, p in enumerate(new, 1)]
    pipe = r.pipeline().hset(KEY, mapping={p["id"]: json.dumps(p) for p in parts})
    for p in parts:
        pipe.publish(CHANNEL, json.dumps({"event": "part-added", "kind": "motor", "part": p}))
    pipe.execute()
    return parts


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
    pin = {"part_no": "PIN-9010", "name": "piston-pin", "origin": "japan", "fits": 2}
    added = add_parts([pin, pin])
    assert [p["id"] for p in added] == [9, 10]
    assert fetch_part(9) == added[0]
    seed()  # leave Redis as boot would
    assert is_known_origin("japan") and not is_known_origin("mars")
    print("ok")
