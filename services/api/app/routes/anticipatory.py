"""FastAPI routes for Challenge 1: Anticipatory Commerce."""

from __future__ import annotations

from typing import Any, Optional
from pydantic import BaseModel, Field
from fastapi import APIRouter, Query

from ..anticipatory.agent import AnticipatoryAgent
from ..anticipatory.catalogue import catalogue_instance
from ..anticipatory.evaluator import AnticipatoryEvaluator

router = APIRouter(prefix="/api/anticipatory", tags=["anticipatory"])


class StreamSimulationRequest(BaseModel):
    query: Optional[str] = None
    words: Optional[list[str]] = None
    confidence_threshold: float = Field(0.85, ge=0.5, le=0.99)
    search_budget_limit: int = Field(5, ge=1, le=20)
    ground_truth_target_id: Optional[str] = None


class BenchmarkRunRequest(BaseModel):
    max_samples: Optional[int] = Field(None, ge=5, le=300)


@router.post("/simulate")
def simulate_stream(req: StreamSimulationRequest) -> dict[str, Any]:
    """Simulate streaming request word by word and observe anticipatory decisions."""
    if req.words:
        words = req.words
    elif req.query:
        words = req.query.strip().split()
    else:
        words = ["black", "running", "shoes", "size", "nine", "under", "two", "thousand"]

    agent = AnticipatoryAgent(
        catalogue=catalogue_instance,
        confidence_threshold=req.confidence_threshold,
        search_budget_limit=req.search_budget_limit,
    )

    result = agent.process_stream(words, ground_truth_target_id=req.ground_truth_target_id)
    return {
        "status": "success",
        "query": " ".join(words),
        "total_words": len(words),
        **result,
    }


@router.get("/samples")
def get_curated_samples() -> list[dict[str, Any]]:
    """Return diverse benchmark samples across all challenge scenarios."""
    return [
        {
            "id": "sample-std-1",
            "type": "standard",
            "label": "Standard: Adidas Running Shoes (Early Commit)",
            "query": "looking for Adidas black running shoes size 11 under 3500",
            "description": "Standard multi-filter request with category, brand, color, size, and budget.",
            "target_id": "P0001",
        },
        {
            "id": "sample-corr-1",
            "type": "correction",
            "label": "Correction: Red -> White mid-stream",
            "query": "show me red running shoes size 7 no wait white running shoes from Nike under 3000",
            "description": "Demonstrates mid-request correction detection and filter override.",
            "target_id": "P0004",
        },
        {
            "id": "sample-corr-2",
            "type": "correction",
            "label": "Correction: Black -> Brown T-Shirt",
            "query": "find Puma t-shirt in black actually make that brown size S under 2500",
            "description": "Mid-request color correction overriding cached early search candidates.",
            "target_id": "P0304",
        },
        {
            "id": "sample-late-1",
            "type": "late_constraint",
            "label": "Late Constraint: Brand & size added late",
            "query": "I want grey jeans under 2000 ... oh and brand Levis size M",
            "description": "Late constraint arrival checking committed product compatibility.",
            "target_id": "P0905",
        },
        {
            "id": "sample-hinglish-1",
            "type": "hinglish",
            "label": "Hinglish: Sony Peela (Yellow) Headphones",
            "query": "Sony ka peela headphones dikhao size medium budget do hazaar se kam",
            "description": "Code-mixed Hindi-English with Hindi color (peela) and spoken budget (do hazaar).",
            "target_id": "P0703",
        },
        {
            "id": "sample-hinglish-2",
            "type": "hinglish",
            "label": "Hinglish: Boat Neela (Blue) Smartwatch",
            "query": "mujhe Boat neela smartwatch chahiye size medium me under pandrah hazaar",
            "description": "Hindi intent (chahiye, me), color (neela), and number (pandrah hazaar).",
            "target_id": "P0607",
        },
    ]


@router.get("/catalogue")
def get_catalogue(
    page: int = Query(1, ge=1),
    limit: int = Query(20, ge=1, le=100),
    category: Optional[str] = None,
    brand: Optional[str] = None,
    colour: Optional[str] = None,
    max_price: Optional[int] = None,
) -> dict[str, Any]:
    """Explore and search catalogue products."""
    all_matched = catalogue_instance.search(
        category=category,
        brand=brand,
        colour=colour,
        max_price=max_price,
        limit=1000,
    )
    total = len(all_matched)
    start = (page - 1) * limit
    end = start + limit
    page_items = all_matched[start:end]

    return {
        "total": total,
        "page": page,
        "limit": limit,
        "total_pages": (total + limit - 1) // limit if total > 0 else 1,
        "items": page_items,
        "stats": {
            "total_catalogue_products": len(catalogue_instance.products),
            "categories": sorted(list({p["category"] for p in catalogue_instance.products})),
            "brands": sorted(list({p["brand"] for p in catalogue_instance.products})),
            "colours": sorted(list({p["colour"] for p in catalogue_instance.products})),
        },
    }


@router.post("/benchmark")
def run_benchmark(req: BenchmarkRunRequest) -> dict[str, Any]:
    """Run full ~300 test evaluation and generate official scoring metrics."""
    evaluator = AnticipatoryEvaluator()
    scorecard = evaluator.run_evaluation(max_samples=req.max_samples)
    return scorecard
