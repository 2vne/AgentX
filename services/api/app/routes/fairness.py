"""Fairness Engine API routes for NegotiAgent."""

from __future__ import annotations

from typing import Any
from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel, Field

from ..deps import get_store
from ..store.db import Store
from ..pricing.fairness import FairnessEngine, FairOfferResult, FairnessComparisonResult

router = APIRouter(tags=["fairness"])


class FairnessValidateRequest(BaseModel):
    product_id: str
    quantity: int = Field(..., ge=1)
    buyer_a_id: str = "BUYER-ALPHA"
    buyer_b_id: str = "BUYER-BETA"
    buyer_a_personality: str = "cooperative"
    buyer_b_personality: str = "manipulative"
    seller_config: str = "balanced"


class FairnessCalculateRequest(BaseModel):
    product_id: str
    quantity: int = Field(..., ge=1)
    is_bundle: bool = False
    bundle_size: int = 1
    seller_config: str = "balanced"


@router.post("/api/fairness/validate", response_model=FairnessComparisonResult)
@router.post("/fairness/validate", response_model=FairnessComparisonResult)
def validate_fairness(
    payload: FairnessValidateRequest,
    store: Store = Depends(get_store),
) -> FairnessComparisonResult:
    """Validate that two distinct buyer agents receive strictly equivalent offers for identical inputs."""
    engine = FairnessEngine(store)
    try:
        return engine.verify_fairness_between_buyers(
            product_id=payload.product_id,
            quantity=payload.quantity,
            buyer_a_id=payload.buyer_a_id,
            buyer_b_id=payload.buyer_b_id,
            buyer_a_personality=payload.buyer_a_personality,
            buyer_b_personality=payload.buyer_b_personality,
            seller_config=payload.seller_config,
        )
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))


@router.post("/api/fairness/calculate", response_model=FairOfferResult)
@router.post("/fairness/calculate", response_model=FairOfferResult)
def calculate_fair_offer(
    payload: FairnessCalculateRequest,
    store: Store = Depends(get_store),
) -> FairOfferResult:
    """Compute the deterministic fair counteroffer and applied volume/bundle tiers."""
    engine = FairnessEngine(store)
    try:
        return engine.calculate_fair_offer(
            product_id=payload.product_id,
            quantity=payload.quantity,
            is_bundle=payload.is_bundle,
            bundle_size=payload.bundle_size,
            seller_config=payload.seller_config,
        )
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))


@router.get("/api/fairness/report")
@router.get("/fairness/report")
def get_fairness_report(
    product_id: str | None = Query(None),
    limit: int = Query(50, ge=1, le=200),
    store: Store = Depends(get_store),
) -> dict[str, Any]:
    """Retrieve historical fairness audit records demonstrating reproducible equality across buyers."""
    audits = store.list_fairness_audits(product_id=product_id, limit=limit)
    return {
        "total_audited_offers": len(audits),
        "fairness_guarantee": "Offers are strictly deterministic functions of catalog policy and quantity.",
        "audits": audits,
    }
