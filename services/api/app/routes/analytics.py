"""Analytics and metrics routes for NegotiAgent."""

from __future__ import annotations

from typing import Any
from fastapi import APIRouter, Depends, Query

from ..deps import get_store
from ..store.db import Store

router = APIRouter(prefix="/api/analytics", tags=["analytics"])


@router.get("/overview")
def get_analytics_overview(store: Store = Depends(get_store)) -> dict[str, Any]:
    """Verified, dynamic commerce metrics."""
    return store.get_negotiation_analytics()


@router.get("/negotiations")
def get_negotiations_breakdown(
    limit: int = Query(50, ge=1, le=200),
    store: Store = Depends(get_store),
) -> list[dict[str, Any]]:
    return store.list_negotiations(limit=limit)


@router.get("/deals")
def get_deals_summary(
    limit: int = Query(50, ge=1, le=200),
    store: Store = Depends(get_store),
) -> list[dict[str, Any]]:
    return store.list_deals(limit=limit)

