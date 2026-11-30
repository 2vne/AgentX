"""Benchmark and Evaluation Centre API routes for NegotiaAgent."""

from __future__ import annotations

from pathlib import Path
from typing import Any
from fastapi import APIRouter, Depends, HTTPException, Query, Response
from pydantic import BaseModel, Field

from ..deps import get_store
from ..store.db import Store
from ..benchmarks.engine import BenchmarkConfig, BenchmarkEngine, BenchmarkSummaryMetrics
from ..benchmarks.adapter import AgentXHarnessAdapter

router = APIRouter(tags=["benchmarks"])


@router.post("/api/benchmarks/run", response_model=BenchmarkSummaryMetrics)
@router.post("/benchmarks/run", response_model=BenchmarkSummaryMetrics)
def run_benchmark(
    payload: BenchmarkConfig,
    store: Store = Depends(get_store),
) -> BenchmarkSummaryMetrics:
    """Execute automated benchmark evaluation across selected buyer personalities."""
    engine = BenchmarkEngine(store)
    try:
        return engine.run_benchmark(payload)
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))


@router.get("/api/benchmarks")
@router.get("/benchmarks")
def list_benchmarks(
    limit: int = Query(50, ge=1, le=200),
    store: Store = Depends(get_store),
) -> list[dict[str, Any]]:
    """List historical benchmark evaluation runs."""
    return store.list_benchmarks(limit=limit)


@router.get("/api/benchmarks/compare")
@router.get("/benchmarks/compare")
def compare_seller_configurations(
    iterations: int = Query(2, ge=1, le=5),
    store: Store = Depends(get_store),
) -> dict[str, Any]:
    """Compare conservative vs balanced vs aggressive seller pricing configurations."""
    engine = BenchmarkEngine(store)
    try:
        return engine.compare_configurations(iterations=iterations)
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))


@router.get("/api/benchmarks/official/status")
@router.get("/benchmarks/official/status")
def get_official_starter_kit_status(
    store: Store = Depends(get_store),
) -> dict[str, Any]:
    """Check connectivity with official AgentX starter kit (store.csv, policy.json, harness.py)."""
    workspace_root = Path(__file__).resolve().parents[4]
    adapter = AgentXHarnessAdapter(workspace_root=workspace_root, store=store)
    return adapter.starter_kit_status


@router.get("/api/benchmarks/{benchmark_id}")
@router.get("/benchmarks/{benchmark_id}")
def get_benchmark(
    benchmark_id: str,
    store: Store = Depends(get_store),
) -> dict[str, Any]:
    """Get high-level summary and metrics for a specific benchmark run."""
    bench = store.get_benchmark(benchmark_id)
    if not bench:
        raise HTTPException(status_code=404, detail="Benchmark not found.")
    return bench


@router.get("/api/benchmarks/{benchmark_id}/results")
@router.get("/benchmarks/{benchmark_id}/results")
def get_benchmark_results(
    benchmark_id: str,
    store: Store = Depends(get_store),
) -> list[dict[str, Any]]:
    """Get individual negotiation run details belonging to a benchmark."""
    bench = store.get_benchmark(benchmark_id)
    if not bench:
        raise HTTPException(status_code=404, detail="Benchmark not found.")
    return store.get_benchmark_runs(benchmark_id)


@router.get("/api/benchmarks/{benchmark_id}/export.csv")
@router.get("/benchmarks/{benchmark_id}/export.csv")
def export_benchmark_csv(
    benchmark_id: str,
    store: Store = Depends(get_store),
) -> Response:
    """Export benchmark run results to CSV."""
    engine = BenchmarkEngine(store)
    bench = store.get_benchmark(benchmark_id)
    if not bench:
        raise HTTPException(status_code=404, detail="Benchmark not found.")
    csv_content = engine.export_benchmark_csv(benchmark_id)
    return Response(
        content=csv_content,
        media_type="text/csv",
        headers={"Content-Disposition": f"attachment; filename=benchmark_{benchmark_id}.csv"},
    )
