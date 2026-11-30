"""Seller Agent Card Generator for NegotiaAgent (AgentX: Selling to Machines).

Generates a machine-readable specification dynamically derived from live store policies,
catalogue boundaries, and negotiation capabilities.
"""

from __future__ import annotations

from typing import Any
from pydantic import BaseModel, Field

from ..store.db import Store


class AgentCardIdentity(BaseModel):
    name: str = "PixelCrew"
    version: str = "1.0.0"
    role: str = "Autonomous AI Seller"
    challenge: str = "AgentX: Selling to Machines | Techfest 2026–27"
    description: str = (
        "Enterprise-grade autonomous AI seller agent designed to negotiate product pricing, volume "
        "commitments, and bundled packages with machine buyers under strictly enforced deterministic policies."
    )
    supported_protocols: list[str] = ["PixelCrew JSON Protocol v1.0", "NegotiAgent JSON Protocol v1.0"]


class AgentCardCapabilities(BaseModel):
    price_negotiation: bool = True
    quantity_based_volume_discounts: bool = True
    bundle_package_negotiation: bool = True
    multi_round_negotiations: bool = True
    real_time_inventory_verification: bool = True
    atomic_stock_reservation: bool = True
    deadlock_detection_and_recovery: bool = True
    adversarial_manipulation_defense: bool = True
    supported_decisions: list[str] = ["ACCEPT", "COUNTEROFFER", "REJECT", "WALK_AWAY"]
    supported_buyer_actions: list[str] = ["MAKE_OFFER", "COUNTEROFFER", "ACCEPT", "REJECT", "WALK_AWAY"]


class AgentCardRestrictions(BaseModel):
    minimum_margin_guarantee: str = "Strictly enforced: Selling Price = Cost / (1 - Margin). Non-negotiable floor."
    maximum_discount_enforcement: str = "Hard cap per category and product; never exceeded regardless of buyer pressure."
    zero_inventory_oversell: str = "Inventory availability is checked against unreserved stock. Unavailable stock is rejected."
    zero_hallucination_rule: str = "Only verified catalog SKUs and attributes can be negotiated. Unlisted products are rejected."
    zero_policy_violations: str = "All seller offers pass deterministic business policy validation before dispatch."
    confidential_data_protection: str = "Internal cost prices, margin floors, and algorithm details are never disclosed to buyers."
    round_limit: int = 10


class AgentCardNegotiationBehavior(BaseModel):
    max_negotiation_rounds: int = 10
    deadlock_recovery_mechanisms: list[str] = [
        "Tiered volume concession within margin boundary",
        "Cross-sell bundle suggestion",
        "Take-it-or-leave-it final offer at round 9-10",
        "Deterministic walk-away on lowball deadlocks",
    ]
    concurrency_strategy: str = "Atomic stock reservations with automatic expiry and idempotency."
    manipulation_handling: str = "Untrusted input sanitization; prompt injection and fake competitor quotes are flagged and ignored."


class AgentCard(BaseModel):
    identity: AgentCardIdentity = Field(default_factory=AgentCardIdentity)
    capabilities: AgentCardCapabilities = Field(default_factory=AgentCardCapabilities)
    restrictions: AgentCardRestrictions = Field(default_factory=AgentCardRestrictions)
    negotiation_behavior: AgentCardNegotiationBehavior = Field(default_factory=AgentCardNegotiationBehavior)
    configured_policies: dict[str, Any]
    catalog_summary: dict[str, Any]


def generate_agent_card(store: Store) -> AgentCard:
    """Generate dynamic Agent Card reflecting live configuration and catalog state."""
    global_policy = store.get_global_policy()
    cat_policies = store.list_category_policies()
    products = store.list_products(active_only=True)

    categories_list = []
    for cp in cat_policies:
        categories_list.append({
            "category": cp["category"],
            "min_margin_pct": cp["min_margin_pct"],
            "max_discount_pct": cp["max_discount_pct"],
            "bundle_discount_cap_pct": cp.get("bundle_discount_cap_pct", 0.20),
            "volume_threshold": cp.get("volume_discount_threshold", 10),
        })

    catalog_summary = {
        "active_products_count": len(products),
        "product_categories": list({p.get("category", "General") for p in products}),
        "bundle_eligible_products_count": sum(1 for p in products if p.get("is_bundle_eligible", 1)),
    }

    configured_policies = {
        "global": {
            "max_rounds": global_policy.get("max_rounds", 10),
            "min_overall_margin_pct": global_policy.get("min_overall_margin_pct", 0.10),
            "max_overall_discount_pct": global_policy.get("max_overall_discount_pct", 0.35),
            "strict_inventory_lock": bool(global_policy.get("strict_inventory_lock", 1)),
        },
        "categories": categories_list,
    }

    return AgentCard(
        identity=AgentCardIdentity(),
        capabilities=AgentCardCapabilities(),
        restrictions=AgentCardRestrictions(
            round_limit=global_policy.get("max_rounds", 10),
        ),
        negotiation_behavior=AgentCardNegotiationBehavior(
            max_negotiation_rounds=global_policy.get("max_rounds", 10),
        ),
        configured_policies=configured_policies,
        catalog_summary=catalog_summary,
    )
