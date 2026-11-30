"""Seller Agent Card API routes for NegotiaAgent."""

from __future__ import annotations

from typing import Any
from fastapi import APIRouter, Depends

from ..deps import get_store
from ..store.db import Store
from ..agent_card.generator import AgentCard, generate_agent_card

router = APIRouter(tags=["agent_card"])


@router.get("/api/agent-card", response_model=AgentCard)
@router.get("/agent-card", response_model=AgentCard)
def get_agent_card(
    store: Store = Depends(get_store),
) -> AgentCard:
    """Retrieve machine-readable Seller Agent Card reflecting live policies, capabilities, and restrictions."""
    return generate_agent_card(store)
