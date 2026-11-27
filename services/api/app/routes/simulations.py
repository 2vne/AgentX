"""Multi-agent simulation and benchmark lab routes for NegotiAgent."""

from __future__ import annotations

from typing import Any
from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field

from ..deps import get_store
from ..store.db import Store
from ..negotiation.engine import NegotiationEngine
from ..agents.buyer_simulations import run_single_simulation

router = APIRouter(prefix="/api/simulations", tags=["simulations"])


class SimulationRunRequest(BaseModel):
    personality: str = Field("cooperative", description="cooperative, hard_bargainer, manipulative")
    product_skus: list[str] = Field(..., min_length=1)
    quantities: list[int] = Field(..., min_length=1)
    buyer_id: str | None = None


class BatchBenchmarkRequest(BaseModel):
    iterations_per_personality: int = Field(3, ge=1, le=10)
    product_sku: str | None = None


@router.post("/run")
def run_simulation(
    payload: SimulationRunRequest,
    store: Store = Depends(get_store),
) -> dict[str, Any]:
    engine = NegotiationEngine(store)
    try:
        return run_single_simulation(
            engine=engine,
            store=store,
            personality=payload.personality,
            product_skus=payload.product_skus,
            quantities=payload.quantities,
            buyer_id=payload.buyer_id,
        )
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))


@router.post("/benchmark")
def run_benchmark_suite(
    payload: BatchBenchmarkRequest,
    store: Store = Depends(get_store),
) -> dict[str, Any]:
    """Execute automated benchmark evaluation across all three personalities."""
    engine = NegotiationEngine(store)
    products = store.list_products(active_only=True)
    if not products:
        raise HTTPException(status_code=400, detail="No active products found to benchmark.")

    sku = payload.product_sku or products[0]["sku"]
    personalities = ["cooperative", "hard_bargainer", "manipulative"]

    results = []
    summary_by_personality: dict[str, dict[str, Any]] = {}

    for p in personalities:
        p_results = []
        for i in range(payload.iterations_per_personality):
            sim = run_single_simulation(
                engine=engine,
                store=store,
                personality=p,
                product_skus=[sku],
                quantities=[2],
                buyer_id=f"BENCH-{p.upper()[:4]}-{i+1}",
            )
            p_results.append(sim)
            results.append(sim)

        total = len(p_results)
        agreed = sum(1 for r in p_results if r["status"] == "AGREED")
        violations = sum(r["policy_violations_count"] for r in p_results)
        manipulations = sum(r["manipulation_detected"] for r in p_results)
        avg_rounds = round(sum(r["rounds_count"] for r in p_results) / total, 1)

        summary_by_personality[p] = {
            "total_runs": total,
            "agreed_deals": agreed,
            "failed_negotiations": total - agreed,
            "deal_rate": round(agreed / total, 3),
            "policy_violations": violations,
            "manipulation_defended_count": manipulations,
            "avg_rounds": avg_rounds,
        }

    return {
        "benchmark_summary": summary_by_personality,
        "product_tested": sku,
        "total_simulations": len(results),
        "zero_policy_violations": all(s["policy_violations"] == 0 for s in summary_by_personality.values()),
        "runs": results,
    }

