"""Product and inventory management routes for NegotiAgent."""

from __future__ import annotations

from typing import Any
from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel, Field

from ..deps import get_store
from ..store.db import Store

router = APIRouter(prefix="/api/products", tags=["products"])


class ProductCreate(BaseModel):
    sku: str = Field(..., min_length=2)
    name: str = Field(..., min_length=2)
    category: str = Field(...)
    cost_price_paise: int = Field(..., ge=0)
    selling_price_paise: int = Field(..., ge=0)
    available_inventory: int = Field(0, ge=0)
    description: str = ""
    min_margin_pct: float = Field(0.15, ge=0.0, le=1.0)
    max_discount_pct: float = Field(0.25, ge=0.0, le=1.0)
    is_bundle_eligible: bool = True
    is_active: bool = True


class ProductUpdate(BaseModel):
    name: str | None = None
    description: str | None = None
    category: str | None = None
    cost_price_paise: int | None = None
    selling_price_paise: int | None = None
    min_margin_pct: float | None = None
    max_discount_pct: float | None = None
    is_bundle_eligible: bool | None = None
    is_active: bool | None = None


class InventoryAdjustment(BaseModel):
    change_qty: int = Field(..., description="Quantity to add (positive) or deduct (negative)")
    reason: str = Field("MANUAL_ADJUSTMENT", description="Reason for stock modification")


@router.get("")
def list_products(
    category: str | None = Query(None),
    search: str | None = Query(None),
    active_only: bool = Query(False),
    store: Store = Depends(get_store),
) -> list[dict[str, Any]]:
    return store.list_products(category=category, search=search, active_only=active_only)


@router.post("", status_code=201)
def create_product(
    payload: ProductCreate,
    store: Store = Depends(get_store),
) -> dict[str, Any]:
    existing = store.get_product(payload.sku)
    if existing:
        raise HTTPException(status_code=400, detail=f"Product SKU '{payload.sku}' already exists.")
    return store.create_product(**payload.model_dump())


@router.get("/{product_id}")
def get_product(
    product_id: str,
    store: Store = Depends(get_store),
) -> dict[str, Any]:
    prod = store.get_product(product_id)
    if not prod:
        raise HTTPException(status_code=404, detail="Product not found.")
    return prod


@router.put("/{product_id}")
def update_product(
    product_id: str,
    payload: ProductUpdate,
    store: Store = Depends(get_store),
) -> dict[str, Any]:
    updated = store.update_product(product_id, **payload.model_dump(exclude_unset=True))
    if not updated:
        raise HTTPException(status_code=404, detail="Product not found.")
    return updated


@router.delete("/{product_id}")
def delete_product(
    product_id: str,
    store: Store = Depends(get_store),
) -> dict[str, Any]:
    deleted = store.delete_product(product_id)
    if not deleted:
        raise HTTPException(status_code=404, detail="Product not found.")
    return {"status": "deleted", "product_id": product_id}


@router.post("/{product_id}/inventory")
def adjust_inventory(
    product_id: str,
    payload: InventoryAdjustment,
    store: Store = Depends(get_store),
) -> dict[str, Any]:
    try:
        return store.adjust_inventory(
            product_id=product_id,
            change_qty=payload.change_qty,
            reason=payload.reason,
        )
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))


@router.get("/{product_id}/history")
def get_inventory_history(
    product_id: str,
    limit: int = Query(50, ge=1, le=200),
    store: Store = Depends(get_store),
) -> list[dict[str, Any]]:
    return store.get_inventory_history(product_id=product_id, limit=limit)

