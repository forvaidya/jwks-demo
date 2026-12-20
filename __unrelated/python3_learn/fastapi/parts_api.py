"""Parts routes: GET /motor-parts[?origin=japan], GET /motor-part/{part_id}."""
from fastapi import APIRouter, HTTPException

from parts_data import fetch_part, filter_parts

router = APIRouter(tags=["motor-parts"])


@router.get("/motor-parts")
def list_parts(origin: str | None = None):  # /motor-parts or /motor-parts?origin=japan
    return filter_parts(origin)


@router.get("/motor-part/{part_id}")
def get_part(part_id: int):
    part = fetch_part(part_id)
    if part is None:
        raise HTTPException(404, "part not found")
    return part
