"""Electrical routes: GET /elec[?origin=japan], GET /elec/{part_id}."""
from fastapi import APIRouter, HTTPException

from elec_data import fetch_elec, filter_elec

router = APIRouter(prefix="/elec", tags=["elec"])


@router.get("")
def list_elec(origin: str | None = None):  # /elec or /elec?origin=japan
    return filter_elec(origin)


@router.get("/{part_id}")
def get_elec(part_id: int):
    part = fetch_elec(part_id)
    if part is None:
        raise HTTPException(404, "part not found")
    return part
