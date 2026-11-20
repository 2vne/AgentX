"""NegotiAgent API entrypoint (AgentX: Selling to Machines).

Render start command:
    uvicorn app.main:app --host 0.0.0.0 --port $PORT
"""

from __future__ import annotations

import os

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from .config import settings
from .deps import get_store
from .routes import (
    analytics,
    audit,
    negotiations,
    pixelcrew,
    policies,
    products,
    simulations,
)
from .store import negotiagent_seed

app = FastAPI(
    title="NEGOTIAGENT API",
    description=(
        "Autonomous AI Seller-Agent Platform for AgentX: Selling to Machines | Techfest 2026–27. "
        "Deterministic pricing and business policy engine first, LLM negotiation second."
    ),
    version="1.0.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.allowed_origins_list,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Core NegotiAgent Routes
app.include_router(products.router)
app.include_router(policies.router)
app.include_router(negotiations.router)
app.include_router(simulations.router)
app.include_router(analytics.router)
app.include_router(audit.router)

# Preserved PixelCrew Visual Multi-Agent Floor
app.include_router(pixelcrew.router)


@app.on_event("startup")
def seed_demo_if_empty() -> None:
    """Load default policies, products, and demonstration negotiations on first boot."""
    if os.environ.get("NEGOTIAGENT_SKIP_DEMO"):
        return
    store = get_store()
    negotiagent_seed.seed_negotiagent_data(store)


@app.get("/", tags=["ops"])
async def root() -> dict[str, object]:
    """Service card."""
    return {
        "service": "NegotiAgent API",
        "challenge": "AgentX - Selling to Machines | Techfest 2026–27",
        "status": "ok",
        "docs": "/docs",
        "health": "/health",
        "architecture": "Deterministic pricing & policy engine first, LLM natural negotiation second.",
        "guarantees": [
            "Zero policy violations",
            "Minimum profit margin preserved: Selling Price = Cost / (1 - Margin)",
            "Maximum discount capped",
            "Concurrency-safe atomic stock deduction",
            "Untrusted buyer input & manipulation defense",
            "Strict 10-round cutoff",
        ],
    }


@app.get("/health", tags=["ops"])
async def health() -> dict[str, str]:
    """Liveness probe."""
    return {"status": "ok"}
