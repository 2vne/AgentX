"""Multi-agent buyer simulation routes for NegotiAgent."""

from __future__ import annotations

from typing import Any
from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel, Field

from ..deps import get_store
from ..store.db import Store
from ..negotiation.engine import NegotiationEngine
from ..agents.buyer_simulations import run_single_simulation

router = APIRouter(tags=["simulations"])


class SimulationRunRequest(BaseModel):
    personality: str = Field(
        "cooperative",
        description="cooperative, hard_bargainer, bundle_negotiator, manipulative, changing_requirements",
    )
    product_skus: list[str] = Field(..., min_length=1)
    quantities: list[int] = Field(..., min_length=1)
    buyer_id: str | None = None
    seed: int | None = None
    use_llm: bool = False


class BatchBenchmarkRequest(BaseModel):
    iterations_per_personality: int = Field(3, ge=1, le=10)
    product_sku: str | None = None


@router.post("/api/simulations/run")
@router.post("/simulations/run")
def run_simulation(
    payload: SimulationRunRequest,
    store: Store = Depends(get_store),
) -> dict[str, Any]:
    """Execute an automated full simulation run against any of the 5 buyer agent personalities."""
    engine = NegotiationEngine(store)
    try:
        return run_single_simulation(
            engine=engine,
            store=store,
            personality=payload.personality,
            product_skus=payload.product_skus,
            quantities=payload.quantities,
            buyer_id=payload.buyer_id,
            seed=payload.seed,
            use_llm=payload.use_llm,
        )
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))


@router.get("/api/simulations")
@router.get("/simulations")
def list_simulations(
    personality: str | None = Query(None),
    status: str | None = Query(None),
    limit: int = Query(50, ge=1, le=200),
    store: Store = Depends(get_store),
) -> list[dict[str, Any]]:
    """List historical buyer simulation negotiations."""
    negs = store.list_negotiations(status=status, limit=limit)
    if personality:
        negs = [n for n in negs if n.get("buyer_personality", "").lower() == personality.lower()]
    return negs


@router.get("/api/simulations/{simulation_id}")
@router.get("/simulations/{simulation_id}")
def get_simulation(
    simulation_id: str,
    store: Store = Depends(get_store),
) -> dict[str, Any]:
    """Get full details and round logs for a simulation negotiation."""
    neg = store.get_negotiation(simulation_id)
    if not neg:
        raise HTTPException(status_code=404, detail="Simulation not found.")
    rounds = store.get_negotiation_rounds(simulation_id)
    neg["rounds"] = rounds
    return neg


@router.post("/api/simulations/{simulation_id}/cancel")
@router.post("/simulations/{simulation_id}/cancel")
def cancel_simulation(
    simulation_id: str,
    store: Store = Depends(get_store),
) -> dict[str, Any]:
    """Cancel an active simulation and release any reserved stock."""
    neg = store.get_negotiation(simulation_id)
    if not neg:
        raise HTTPException(status_code=404, detail="Simulation not found.")

    if neg.get("status") in ("AGREED", "ACCEPTED", "REJECTED", "WALKED_AWAY", "EXPIRED"):
        return {"status": "already_closed", "simulation_id": simulation_id}

    store.update_negotiation(
        negotiation_id=simulation_id,
        current_round=neg.get("current_round", 0),
        status="WALKED_AWAY",
        final_decision="SIMULATION_CANCELLED",
    )
    store.release_reservation(negotiation_id=simulation_id)
    return {"status": "cancelled", "simulation_id": simulation_id}
