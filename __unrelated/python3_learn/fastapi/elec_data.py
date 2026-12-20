"""Electrical parts data + filter/fetch logic. No FastAPI here."""

# ponytail: in-memory list, swap for a DB when persistence matters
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


def filter_elec(origin: str | None = None) -> list[dict]:
    if origin is None:
        return ELEC_PARTS
    return [p for p in ELEC_PARTS if p["origin"] == origin.lower()]


def fetch_elec(part_id: int) -> dict | None:
    return next((p for p in ELEC_PARTS if p["id"] == part_id), None)


if __name__ == "__main__":
    assert len(filter_elec()) == len(ELEC_PARTS)
    assert all(p["origin"] == "japan" for p in filter_elec("Japan"))
    assert len(filter_elec("japan")) + len(filter_elec("india")) == len(ELEC_PARTS)
    assert filter_elec("mars") == []
    assert fetch_elec(3)["name"] == "transistor"
    assert fetch_elec(99) is None
    print("ok")
