"""Parts routes: GET /parts[?origin=japan], GET /parts/{part_id}."""
from fastapi import APIRouter, HTTPException

from parts_data import fetch_part, filter_parts

router = APIRouter(prefix="/parts", tags=["parts"])


@router.get("")
def list_parts(origin: str | None = None):  # /parts or /parts?origin=japan
    return filter_parts(origin)


@router.get("/{part_id}")
def get_part(part_id: int):
    part = fetch_part(part_id)
    if part is None:
        raise HTTPException(404, "part not found")
    return part
