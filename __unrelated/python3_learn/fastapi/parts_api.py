"""Parts routes: GET /motor-parts[?origin=japan], GET /motor-part/{part_id}."""
from typing import Annotated

from fastapi import APIRouter, HTTPException, Query
from pydantic import BaseModel

from parts_data import fetch_part, filter_parts

router = APIRouter(tags=["motor-parts"])


class MotorPartsQuery(BaseModel):
    model_config = {"extra": "forbid"}  # unknown params like ?made_using=cnc -> 422
    origin: str | None = None


@router.get("/motor-parts")
def list_parts(q: Annotated[MotorPartsQuery, Query()]):  # /motor-parts or /motor-parts?origin=japan
    return filter_parts(q.origin)


@router.get("/motor-part/{part_id}")
def get_part(part_id: int):
    part = fetch_part(part_id)
    if part is None:
        raise HTTPException(404, "part not found")
    return part
