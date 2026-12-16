"""Catalogue and estimate endpoints. Pure computation: nothing is stored here."""

from typing import Literal

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel

from app.engine.catalog import load_catalog
from app.engine.optimizer import EngineInputError, optimize_workload
from app.engine.types import Workload, WorkloadReport

router = APIRouter(tags=["engine"])


class ModelSummary(BaseModel):
    id: str
    name: str
    provider: str
    provider_name: str
    tier_label: Literal["flagship", "mid", "small"]
    status: Literal["current", "legacy", "preview"]
    context_window: int | None
    recommendable: bool
    input_price: float
    output_price: float


class CatalogResponse(BaseModel):
    pricing_version: str
    models: list[ModelSummary]


@router.get("/models")
def list_models() -> CatalogResponse:
    """Models a visitor can pick as their current model, with headline list prices."""
    catalog = load_catalog()
    models = [
        ModelSummary(
            id=m.id,
            name=m.name,
            provider=m.provider,
            provider_name=catalog.providers[m.provider].name,
            tier_label=m.tier_label,
            status=m.status,
            context_window=m.context_window,
            recommendable=catalog.is_recommendable(m.id),
            input_price=m.bands[0].input,
            output_price=m.bands[0].output,
        )
        for m in catalog.models.values()
    ]
    return CatalogResponse(pricing_version=catalog.pricing_version, models=models)


@router.post("/estimate")
def estimate(workload: Workload) -> WorkloadReport:
    """Run the deterministic cost engine on a workload. No LLM, no storage."""
    try:
        return optimize_workload(workload)
    except EngineInputError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
