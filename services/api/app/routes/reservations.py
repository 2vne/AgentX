"""Inventory Stock Reservations API routes for NegotiAgent."""

from __future__ import annotations

from typing import Any
from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel, Field

from ..deps import get_store
from ..store.db import Store

router = APIRouter(tags=["reservations"])


class ReservationCreateRequest(BaseModel):
    negotiation_id: str
    product_id: str
    quantity: int = Field(..., ge=1)
    duration_seconds: int = Field(300, ge=30, le=3600)


@router.get("/api/reservations")
@router.get("/reservations")
def list_reservations(
    status: str | None = Query(None, description="ACTIVE, RELEASED, CONSUMED, EXPIRED"),
    negotiation_id: str | None = Query(None),
    limit: int = Query(50, ge=1, le=200),
    store: Store = Depends(get_store),
) -> list[dict[str, Any]]:
    """List inventory stock reservations."""
    return store.list_reservations(status=status, negotiation_id=negotiation_id, limit=limit)


@router.post("/api/reservations/reserve", status_code=201)
@router.post("/reservations/reserve", status_code=201)
def create_reservation(
    payload: ReservationCreateRequest,
    store: Store = Depends(get_store),
) -> dict[str, Any]:
    """Atomically create a temporary inventory reservation for a negotiation."""
    try:
        return store.create_reservation(
            negotiation_id=payload.negotiation_id,
            product_id=payload.product_id,
            quantity=payload.quantity,
            duration_seconds=payload.duration_seconds,
        )
    except ValueError as e:
        raise HTTPException(status_code=409, detail=str(e))


@router.get("/api/reservations/{reservation_id}")
@router.get("/reservations/{reservation_id}")
def get_reservation(
    reservation_id: str,
    store: Store = Depends(get_store),
) -> dict[str, Any]:
    """Get reservation details by ID."""
    res = store.get_reservation(reservation_id)
    if not res:
        raise HTTPException(status_code=404, detail="Reservation not found.")
    return res


@router.post("/api/reservations/{reservation_id}/release")
@router.post("/reservations/{reservation_id}/release")
def release_reservation(
    reservation_id: str,
    store: Store = Depends(get_store),
) -> dict[str, Any]:
    """Release an active inventory reservation back into available stock."""
    count = store.release_reservation(reservation_id=reservation_id)
    if count == 0:
        raise HTTPException(status_code=404, detail="No active reservation found with this ID to release.")
    return {"status": "released", "reservation_id": reservation_id}
