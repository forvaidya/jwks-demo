"""Electrical routes: GET /elec-parts[?origin=japan], GET /elec-part/{part_id}."""
from fastapi import APIRouter, HTTPException

from elec_data import fetch_elec, filter_elec

router = APIRouter(tags=["elec-parts"])


@router.get("/elec-parts")
def list_elec(origin: str | None = None):  # /elec-parts or /elec-parts?origin=japan
    return filter_elec(origin)


@router.get("/elec-part/{part_id}")
def get_elec(part_id: int):
    part = fetch_elec(part_id)
    if part is None:
        raise HTTPException(404, "part not found")
    return part
