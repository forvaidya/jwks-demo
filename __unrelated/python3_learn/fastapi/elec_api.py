"""Electrical routes: GET|POST /elec-parts[?origin=japan], GET /elec-part/{part_id}."""

from typing import Annotated

from fastapi import APIRouter, Body, HTTPException, Path, Query
from pydantic import AfterValidator, BaseModel, Field

from elec_data import ORIGINS, add_parts, fetch_elec, filter_elec, is_known_origin


def known_origin(origin: str) -> str:
    if not is_known_origin(origin):
        raise ValueError(f"unknown origin {origin!r}; allowed values are in Redis set {ORIGINS}")
    return origin


# allowed values live in Redis, so add a country with SADD instead of a code change
Origin = Annotated[str, AfterValidator(known_origin), Field(json_schema_extra={"x-origins-set": ORIGINS})]

router = APIRouter(tags=["elec-parts"])


class ElecPartsQuery(BaseModel):
    model_config = {"extra": "forbid"}  # unknown params like ?made_using=cnc -> 422
    origin: Annotated[
        Origin | None,
        Field(
            description=f"Country of origin, one of Redis set {ORIGINS}; omit to list every electrical part",
            examples=["japan"],
        ),
    ] = None  # ?origin=mars -> 422


class NewElecPart(BaseModel):
    model_config = {"extra": "forbid"}  # unknown fields, or a client-sent id -> 422
    part_no: Annotated[str, Field(pattern=r"^[A-Z]{3}-\d{4}$", description="Part number", examples=["PIN-9010"])]
    name: Annotated[str, Field(min_length=1, max_length=50, description="Part name", examples=["led"])]
    origin: Annotated[Origin, Field(description=f"Country of origin, one of Redis set {ORIGINS}", examples=["japan"])]
    rating: Annotated[str, Field(min_length=1, max_length=20, description="Electrical rating", examples=["3V"])]
    make: Annotated[str | None, Field(max_length=50, description="Manufacturer", examples=["huawei"])] = None


class NoQuery(BaseModel):
    model_config = {"extra": "forbid"}  # single-part route takes no query params


@router.get("/elec-parts")
def list_elec(q: Annotated[ElecPartsQuery, Query()]):  # /elec-parts or /elec-parts?origin=japan
    return filter_elec(q.origin)


@router.post("/elec-parts", status_code=201)
def add_elec_parts(
    parts: Annotated[
        list[NewElecPart],
        Body(min_length=1, max_length=100, description="1 to 100 electrical parts; ids are generated"),
    ],
):
    return add_parts([p.model_dump() for p in parts])


@router.get("/elec-part/{part_id}")
def get_elec(
    part_id: Annotated[int, Path(description="Id of the electrical part", examples=[2])],
    _: Annotated[NoQuery, Query()],
):
    part = fetch_elec(part_id)
    if part is None:
        raise HTTPException(404, "part not found")
    return part
