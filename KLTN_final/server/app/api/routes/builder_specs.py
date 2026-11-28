"""
builder_specs.py — API routes for 3D PC Builder

Serves normalized spec data and enhanced compatibility checking.
"""

from fastapi import APIRouter
from pydantic import BaseModel, Field
from typing import Any

from app.services.builder_data import load_all_builder_specs, check_builder_compatibility

router = APIRouter()


class BuilderCompatibilityRequest(BaseModel):
    selections: dict[str, dict[str, Any]] = Field(
        ...,
        description="Dict keyed by componentType, value is the full product dict with specs"
    )


@router.get("/specs")
async def get_builder_specs():
    """Return all builder-ready specs from normalized data + prices."""
    return load_all_builder_specs()


@router.post("/check-compatibility")
async def check_compatibility(payload: BuilderCompatibilityRequest):
    """Enhanced compatibility check using normalized spec data."""
    return check_builder_compatibility(payload.selections)
