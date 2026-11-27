"""Policy management routes for NegotiAgent."""

from __future__ import annotations

from typing import Any
from fastapi import APIRouter, Depends
from pydantic import BaseModel, Field

from ..deps import get_store
from ..store.db import Store

router = APIRouter(prefix="/api/policies", tags=["policies"])


class CategoryPolicyInput(BaseModel):
    category: str = Field(...)
    min_margin_pct: float = Field(..., ge=0.0, le=1.0)
    max_discount_pct: float = Field(..., ge=0.0, le=1.0)
    bundle_discount_cap_pct: float = Field(0.20, ge=0.0, le=1.0)
    volume_discount_threshold: int = Field(10, ge=1)
    volume_discount_pct: float = Field(0.05, ge=0.0, le=1.0)


class GlobalPolicyInput(BaseModel):
    max_rounds: int = Field(10, ge=1, le=10)
    min_overall_margin_pct: float = Field(0.10, ge=0.0, le=1.0)
    max_overall_discount_pct: float = Field(0.35, ge=0.0, le=1.0)
    strict_inventory_lock: bool = True
    disallow_unlisted_products: bool = True


@router.get("")
def get_policies(store: Store = Depends(get_store)) -> dict[str, Any]:
    return {
        "global": store.get_global_policy(),
        "categories": store.list_category_policies(),
    }


@router.put("/category")
def update_category_policy(
    payload: CategoryPolicyInput,
    store: Store = Depends(get_store),
) -> dict[str, Any]:
    res = store.upsert_category_policy(**payload.model_dump())
    store.record_audit_event("CATEGORY_POLICY_UPDATED", payload.category, "admin", payload.model_dump())
    return res


@router.put("/global")
def update_global_policy(
    payload: GlobalPolicyInput,
    store: Store = Depends(get_store),
) -> dict[str, Any]:
    res = store.upsert_global_policy(**payload.model_dump())
    store.record_audit_event("GLOBAL_POLICY_UPDATED", "global", "admin", payload.model_dump())
    return res

