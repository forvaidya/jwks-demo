"""Electrical parts data + filter/fetch logic. Seeded into Redis on boot."""

import json
import os

import redis

r = redis.Redis.from_url(os.environ.get("REDIS_URL", "redis://localhost:6380/0"), decode_responses=True)
KEY = "elec"  # hash: id -> part json

# seed data, written to Redis by seed(); reads below go to Redis only
ELEC_PARTS = [
    {"id": 1, "part_no": "WIR-1100", "name": "wire", "origin": "india", "rating": "15A"},
    {"id": 2, "part_no": "BLB-2200", "name": "bulb", "origin": "japan", "rating": "60W"},
    {"id": 3, "part_no": "TRN-3300", "name": "transistor", "origin": "japan", "rating": "40V"},
    {"id": 4, "part_no": "RES-4400", "name": "resistor", "origin": "india", "rating": "10kOhm"},
    {"id": 5, "part_no": "CAP-5500", "name": "capacitor", "origin": "japan", "rating": "100uF"},
    {"id": 6, "part_no": "DIO-6600", "name": "diode", "origin": "india", "rating": "1A"},
    {"id": 7, "part_no": "FUS-7700", "name": "fuse", "origin": "india", "rating": "5A"},
    {"id": 8, "part_no": "RLY-8800", "name": "relay", "origin": "japan", "rating": "12V"},
]


def seed() -> None:
    # transaction: readers never see a half-written hash
    r.pipeline().delete(KEY).hset(KEY, mapping={p["id"]: json.dumps(p) for p in ELEC_PARTS}).execute()


def filter_elec(origin: str | None = None) -> list[dict]:
    # ponytail: filters in Python over HVALS, add a per-origin set index if the list grows large
    parts = sorted((json.loads(v) for v in r.hvals(KEY)), key=lambda p: p["id"])
    if origin is None:
        return parts
    return [p for p in parts if p["origin"] == origin.lower()]


def fetch_elec(part_id: int) -> dict | None:
    v = r.hget(KEY, part_id)
    return json.loads(v) if v else None


if __name__ == "__main__":
    seed()
    assert filter_elec() == ELEC_PARTS
    assert all(p["origin"] == "japan" for p in filter_elec("Japan"))
    assert len(filter_elec("japan")) + len(filter_elec("india")) == len(ELEC_PARTS)
    assert filter_elec("mars") == []
    assert fetch_elec(3)["name"] == "transistor"
    assert fetch_elec(99) is None
    print("ok")
