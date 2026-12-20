"""Parts routes: GET /motor-parts[?origin=japan], GET /motor-part/{part_id}."""
from typing import Annotated, Literal

from fastapi import APIRouter, HTTPException, Query
from pydantic import BaseModel

from parts_data import fetch_part, filter_parts

router = APIRouter(tags=["motor-parts"])


class MotorPartsQuery(BaseModel):
    model_config = {"extra": "forbid"}  # unknown params like ?made_using=cnc -> 422
    origin: Literal["india", "japan"] | None = None  # ?origin=mars -> 422


class NoQuery(BaseModel):
    model_config = {"extra": "forbid"}  # single-part route takes no query params


@router.get("/motor-parts")
def list_parts(q: Annotated[MotorPartsQuery, Query()]):  # /motor-parts or /motor-parts?origin=japan
    return filter_parts(q.origin)


@router.get("/motor-part/{part_id}")
def get_part(part_id: int, _: Annotated[NoQuery, Query()]):
    part = fetch_part(part_id)
    if part is None:
        raise HTTPException(404, "part not found")
    return part
