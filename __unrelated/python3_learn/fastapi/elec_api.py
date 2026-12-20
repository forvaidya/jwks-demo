"""Electrical routes: GET /elec-parts[?origin=japan], GET /elec-part/{part_id}."""

from typing import Annotated, Literal

from fastapi import APIRouter, HTTPException, Path, Query
from pydantic import BaseModel, Field

from elec_data import fetch_elec, filter_elec

router = APIRouter(tags=["elec-parts"])


class ElecPartsQuery(BaseModel):
    model_config = {"extra": "forbid"}  # unknown params like ?made_using=cnc -> 422
    origin: Annotated[
        Literal["india", "japan"] | None,
        Field(description="Country of origin; omit to list every electrical part", examples=["japan"]),
    ] = None  # ?origin=mars -> 422


class NoQuery(BaseModel):
    model_config = {"extra": "forbid"}  # single-part route takes no query params


@router.get("/elec-parts")
def list_elec(q: Annotated[ElecPartsQuery, Query()]):  # /elec-parts or /elec-parts?origin=japan
    return filter_elec(q.origin)


@router.get("/elec-part/{part_id}")
def get_elec(
    part_id: Annotated[int, Path(description="Id of the electrical part", examples=[2])],
    _: Annotated[NoQuery, Query()],
):
    part = fetch_elec(part_id)
    if part is None:
        raise HTTPException(404, "part not found")
    return part
