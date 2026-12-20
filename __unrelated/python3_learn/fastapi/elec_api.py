"""Electrical routes: GET /elec-parts[?origin=japan], GET /elec-part/{part_id}."""
from typing import Annotated

from fastapi import APIRouter, HTTPException, Query
from pydantic import BaseModel

from elec_data import fetch_elec, filter_elec

router = APIRouter(tags=["elec-parts"])


class ElecPartsQuery(BaseModel):
    model_config = {"extra": "forbid"}  # unknown params like ?made_using=cnc -> 422
    origin: str | None = None


@router.get("/elec-parts")
def list_elec(q: Annotated[ElecPartsQuery, Query()]):  # /elec-parts or /elec-parts?origin=japan
    return filter_elec(q.origin)


@router.get("/elec-part/{part_id}")
def get_elec(part_id: int):
    part = fetch_elec(part_id)
    if part is None:
        raise HTTPException(404, "part not found")
    return part
