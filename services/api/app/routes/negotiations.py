"""Negotiation endpoints for NegotiAgent."""

from __future__ import annotations

from typing import Any
from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel, Field

from ..deps import get_store
from ..store.db import Store
from ..negotiation.engine import NegotiationEngine
from ..negotiation.protocol import BuyerNegotiationMessage, ProtocolItem, SellerNegotiationResponse

router = APIRouter(prefix="/api/negotiations", tags=["negotiations"])


class NegotiationInit(BaseModel):
    buyer_id: str = Field(..., description="Buyer identifier")
    buyer_personality: str = Field("cooperative", description="cooperative, hard_bargainer, manipulative, manual")
    requested_items: list[dict[str, Any]] = Field(..., min_length=1)
    max_rounds: int = Field(10, ge=1, le=10)


@router.get("")
def list_negotiations(
    status: str | None = Query(None),
    buyer_id: str | None = Query(None),
    limit: int = Query(50, ge=1, le=200),
    store: Store = Depends(get_store),
) -> list[dict[str, Any]]:
    return store.list_negotiations(status=status, buyer_id=buyer_id, limit=limit)


@router.post("", status_code=201)
def create_negotiation(
    payload: NegotiationInit,
    store: Store = Depends(get_store),
) -> dict[str, Any]:
    return store.create_negotiation(
        buyer_id=payload.buyer_id,
        buyer_personality=payload.buyer_personality,
        requested_items=payload.requested_items,
        max_rounds=payload.max_rounds,
    )


@router.get("/{negotiation_id}")
def get_negotiation(
    negotiation_id: str,
    store: Store = Depends(get_store),
) -> dict[str, Any]:
    neg = store.get_negotiation(negotiation_id)
    if not neg:
        raise HTTPException(status_code=404, detail="Negotiation not found.")
    rounds = store.get_negotiation_rounds(negotiation_id)
    neg["rounds"] = rounds
    return neg


@router.post("/{negotiation_id}/offer", response_model=SellerNegotiationResponse)
def submit_offer(
    negotiation_id: str,
    buyer_msg: BuyerNegotiationMessage,
    store: Store = Depends(get_store),
) -> SellerNegotiationResponse:
    if buyer_msg.negotiation_id != negotiation_id:
        raise HTTPException(status_code=400, detail="Negotiation ID mismatch between URL and payload.")
    engine = NegotiationEngine(store)
    return engine.process_round(buyer_msg)


@router.post("/{negotiation_id}/close")
def close_negotiation(
    negotiation_id: str,
    store: Store = Depends(get_store),
) -> dict[str, Any]:
    neg = store.get_negotiation(negotiation_id)
    if not neg:
        raise HTTPException(status_code=404, detail="Negotiation not found.")
    if neg.get("status") == "AGREED":
        return {"status": "already_closed", "negotiation_id": negotiation_id}

    # Mark as completed
    store.update_negotiation(
        negotiation_id=negotiation_id,
        current_round=neg.get("current_round", 1),
        status="AGREED",
        final_decision="MANUAL_ACCEPT",
    )
    return {"status": "closed", "negotiation_id": negotiation_id}


@router.get("/{negotiation_id}/state")
def get_negotiation_state(
    negotiation_id: str,
    store: Store = Depends(get_store),
) -> dict[str, Any]:
    """Get the current finite state machine status and metrics for a negotiation."""
    neg = store.get_negotiation(negotiation_id)
    if not neg:
        raise HTTPException(status_code=404, detail="Negotiation not found.")
    return {
        "negotiation_id": negotiation_id,
        "status": neg.get("status", "INITIATED"),
        "current_round": neg.get("current_round", 0),
        "max_rounds": neg.get("max_rounds", 10),
        "is_terminal": neg.get("status") in ("AGREED", "ACCEPTED", "REJECTED", "WALKED_AWAY", "EXPIRED"),
        "final_decision": neg.get("final_decision"),
        "agreed_deal_value_paise": neg.get("agreed_deal_value_paise"),
        "agreed_profit_paise": neg.get("agreed_profit_paise"),
        "policy_violations_count": neg.get("policy_violations_count", 0),
        "manipulation_detected": bool(neg.get("manipulation_detected", 0)),
        "updated_at": neg.get("updated_at"),
    }


@router.get("/{negotiation_id}/history")
def get_negotiation_history(
    negotiation_id: str,
    store: Store = Depends(get_store),
) -> list[dict[str, Any]]:
    """Get complete chronological round-by-round negotiation exchange history."""
    neg = store.get_negotiation(negotiation_id)
    if not neg:
        raise HTTPException(status_code=404, detail="Negotiation not found.")
    return store.get_negotiation_rounds(negotiation_id)


