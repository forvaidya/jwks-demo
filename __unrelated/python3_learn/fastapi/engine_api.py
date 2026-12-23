"""Parts routes: GET|POST /motor-parts[?origin=japan], GET /motor-part/{part_id}."""

from typing import Annotated

from fastapi import APIRouter, Body, HTTPException, Path, Query
from pydantic import AfterValidator, BaseModel, Field

from engine_data import ORIGINS, add_parts, fetch_part, filter_parts, is_known_origin


def known_origin(origin: str) -> str:
    if not is_known_origin(origin):
        raise ValueError(f"unknown origin {origin!r}; allowed values are in Redis set {ORIGINS}")
    return origin


# allowed values live in Redis, so add a country with SADD instead of a code change
Origin = Annotated[str, AfterValidator(known_origin), Field(json_schema_extra={"x-origins-set": ORIGINS})]

router = APIRouter(tags=["motor-parts"])


class MotorPartsQuery(BaseModel):
    model_config = {"extra": "forbid"}  # unknown params like ?made_using=cnc -> 422
    origin: Annotated[
        Origin | None,
        Field(
            description=f"Country of origin, one of Redis set {ORIGINS}; omit to list every motor part",
            examples=["japan"],
        ),
    ] = None  # ?origin=mars -> 422


class NewMotorPart(BaseModel):
    model_config = {"extra": "forbid"}  # unknown fields, or a client-sent id -> 422
    part_no: Annotated[str, Field(pattern=r"^[A-Z]{3}-\d{4}$", description="Part number", examples=["PIN-9010"])]
    name: Annotated[str, Field(min_length=1, max_length=50, description="Part name", examples=["piston-pin"])]
    origin: Annotated[Origin, Field(description=f"Country of origin, one of Redis set {ORIGINS}", examples=["japan"])]
    fits: Annotated[int | None, Field(description="Id of the motor part this one fits into", examples=[1])] = None


class NoQuery(BaseModel):
    model_config = {"extra": "forbid"}  # single-part route takes no query params


@router.get("/motor-parts")
def list_parts(q: Annotated[MotorPartsQuery, Query()]):  # /motor-parts or /motor-parts?origin=japan
    return filter_parts(q.origin)


@router.post("/motor-parts", status_code=201)
def add_motor_parts(
    parts: Annotated[
        list[NewMotorPart], Body(min_length=1, max_length=100, description="1 to 100 motor parts; ids are generated")
    ],
):
    return add_parts([p.model_dump() for p in parts])


@router.get("/motor-part/{part_id}")
def get_part(
    part_id: Annotated[int, Path(description="Id of the motor part", examples=[2])],
    _: Annotated[NoQuery, Query()],
):
    part = fetch_part(part_id)
    if part is None:
        raise HTTPException(404, "part not found")
    return part
