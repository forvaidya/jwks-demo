"""Motor parts data + filter/fetch logic. No FastAPI here."""

# ponytail: in-memory list, swap for a DB when persistence matters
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


def filter_parts(origin: str | None = None) -> list[dict]:
    if origin is None:
        return PARTS
    return [p for p in PARTS if p["origin"] == origin.lower()]


def fetch_part(part_id: int) -> dict | None:
    return next((p for p in PARTS if p["id"] == part_id), None)


if __name__ == "__main__":
    assert len(filter_parts()) == len(PARTS)
    assert all(p["origin"] == "japan" for p in filter_parts("Japan"))
    assert len(filter_parts("japan")) + len(filter_parts("india")) == len(PARTS)
    assert filter_parts("mars") == []
    assert fetch_part(2)["name"] == "piston"
    assert fetch_part(99) is None
    print("ok")
