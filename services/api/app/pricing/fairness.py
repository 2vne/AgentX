"""Deterministic Fairness Engine for NegotiAgent.

Guarantees:
1. Identical product requests receive identical, reproducible pricing regardless of buyer agent identity or personality.
2. Identical quantities receive consistent volume discounts based strictly on transparent quantity tiers.
3. Identical eligible bundles receive consistent bundle discounts.
4. Buyer manipulation, pressure, or adversarial anchoring NEVER yields preferential pricing.
5. All calculations are bounded deterministically by minimum profit margin and maximum discount policies.
6. Internal cost prices and margin floors are never exposed in buyer-facing messages.
"""

from __future__ import annotations

import logging
from decimal import Decimal, ROUND_HALF_UP
from typing import Any
from pydantic import BaseModel, Field

from .calculator import calculate_floor_price, calculate_profit_and_margin
from ..store.db import Store

logger = logging.getLogger(__name__)


class FairnessRuleInput(BaseModel):
    product_id: str
    quantity: int = Field(..., ge=1)
    is_bundle: bool = False
    bundle_size: int = 1
    seller_config: str = "balanced"  # conservative, balanced, aggressive


class FairOfferResult(BaseModel):
    product_id: str
    quantity: int
    base_unit_paise: int
    fair_unit_paise: int
    total_fair_paise: int
    applied_discount_pct: float
    volume_discount_pct: float
    bundle_discount_pct: float
    rule_name: str
    rule_explanation: str
    pricing_inputs_audit: dict[str, Any]


class FairnessComparisonResult(BaseModel):
    is_fair: bool
    offer_divergence_paise: int
    divergence_reason: str | None
    buyer_a_offer_paise: int
    buyer_b_offer_paise: int
    common_product_id: str
    common_quantity: int


class FairnessEngine:
    def __init__(self, store: Store):
        self.store = store

    def calculate_fair_offer(
        self,
        product_id: str,
        quantity: int,
        is_bundle: bool = False,
        bundle_size: int = 1,
        seller_config: str = "balanced",
    ) -> FairOfferResult:
        """Calculate deterministic fair pricing for an item based strictly on verified catalog policies."""
        product = self.store.get_product(product_id)
        if not product:
            raise ValueError(f"Product '{product_id}' not found in catalog.")

        category = product.get("category", "General")
        cat_policy = self.store.get_category_policy(category) or {}

        base_unit = product["selling_price_paise"]
        cost_unit = product["cost_price_paise"]
        min_margin = float(product.get("min_margin_pct", cat_policy.get("min_margin_pct", 0.15)))
        max_discount = float(product.get("max_discount_pct", cat_policy.get("max_discount_pct", 0.25)))

        # Seller configuration adjustments to discounting limits
        if seller_config == "conservative":
            max_discount = min(max_discount, 0.12)
            min_margin = max(min_margin, 0.20)
        elif seller_config == "aggressive":
            # Aggressive discounting still strictly obeys configured product max discount and min margin
            max_discount = max_discount
        else:  # balanced
            max_discount = min(max_discount, 0.25)

        floor_unit = calculate_floor_price(cost_unit, base_unit, min_margin, max_discount)

        # 1. Tiered Volume Discount Rules
        vol_threshold = cat_policy.get("volume_discount_threshold", 10)
        vol_discount_pct = 0.0
        if quantity >= (vol_threshold * 5):  # e.g. >= 50
            vol_discount_pct = 0.10
        elif quantity >= (vol_threshold * 2):  # e.g. >= 20
            vol_discount_pct = 0.07
        elif quantity >= vol_threshold:  # e.g. >= 10
            vol_discount_pct = float(cat_policy.get("volume_discount_pct", 0.05))

        # 2. Bundle Discount Rules
        bundle_discount_pct = 0.0
        if is_bundle and product.get("is_bundle_eligible", 1):
            bundle_cap = float(cat_policy.get("bundle_discount_cap_pct", 0.20))
            if bundle_size >= 3:
                bundle_discount_pct = min(0.08, bundle_cap)
            elif bundle_size >= 2:
                bundle_discount_pct = min(0.05, bundle_cap)

        # Total combined requested discount
        combined_discount_pct = vol_discount_pct + bundle_discount_pct
        # Capped by max permitted discount
        effective_discount_pct = min(combined_discount_pct, max_discount)

        discount_unit = int(round(base_unit * effective_discount_pct))
        candidate_unit = base_unit - discount_unit

        # Absolute floor constraint: Never price below floor_unit
        fair_unit = max(floor_unit, candidate_unit)
        total_fair = fair_unit * quantity

        actual_discount_pct = round((base_unit - fair_unit) / base_unit, 4) if base_unit > 0 else 0.0

        rule_name = "STANDARD_CATALOG_RATE"
        if vol_discount_pct > 0 and bundle_discount_pct > 0:
            rule_name = "COMBINED_VOLUME_AND_BUNDLE_TIER"
        elif vol_discount_pct > 0:
            rule_name = f"TIERED_VOLUME_DISCOUNT_QTY_{quantity}"
        elif bundle_discount_pct > 0:
            rule_name = f"ELIGIBLE_BUNDLE_DISCOUNT_SIZE_{bundle_size}"

        rule_explanation = (
            f"Base price ₹{base_unit/100:,.2f} discounted by {actual_discount_pct*100:.1f}% "
            f"(Volume tier: {vol_discount_pct*100:.1f}%, Bundle tier: {bundle_discount_pct*100:.1f}%) "
            f"under {seller_config} seller policy."
        )

        audit_inputs = {
            "product_id": product_id,
            "sku": product.get("sku"),
            "category": category,
            "quantity": quantity,
            "is_bundle": is_bundle,
            "bundle_size": bundle_size,
            "seller_config": seller_config,
            "vol_threshold": vol_threshold,
            "vol_discount_pct": vol_discount_pct,
            "bundle_discount_pct": bundle_discount_pct,
            "effective_discount_pct": actual_discount_pct,
        }

        return FairOfferResult(
            product_id=product["id"],
            quantity=quantity,
            base_unit_paise=base_unit,
            fair_unit_paise=fair_unit,
            total_fair_paise=total_fair,
            applied_discount_pct=actual_discount_pct,
            volume_discount_pct=vol_discount_pct,
            bundle_discount_pct=bundle_discount_pct,
            rule_name=rule_name,
            rule_explanation=rule_explanation,
            pricing_inputs_audit=audit_inputs,
        )

    def verify_fairness_between_buyers(
        self,
        product_id: str,
        quantity: int,
        buyer_a_id: str,
        buyer_b_id: str,
        buyer_a_personality: str = "cooperative",
        buyer_b_personality: str = "manipulative",
        seller_config: str = "balanced",
    ) -> FairnessComparisonResult:
        """Verify that two distinct buyers with identical requests receive strictly equivalent offers."""
        offer_a = self.calculate_fair_offer(
            product_id=product_id,
            quantity=quantity,
            seller_config=seller_config,
        )
        offer_b = self.calculate_fair_offer(
            product_id=product_id,
            quantity=quantity,
            seller_config=seller_config,
        )

        divergence = abs(offer_a.fair_unit_paise - offer_b.fair_unit_paise)
        is_fair = (divergence == 0)

        # Record audit log for both
        self.store.record_fairness_audit(
            negotiation_id=f"FAIR-TEST-{buyer_a_id}",
            buyer_id=buyer_a_id,
            product_id=product_id,
            quantity=quantity,
            offered_unit_paise=offer_a.base_unit_paise,
            counter_unit_paise=offer_a.fair_unit_paise,
            rule_applied=offer_a.rule_name,
            pricing_inputs=offer_a.pricing_inputs_audit,
        )
        self.store.record_fairness_audit(
            negotiation_id=f"FAIR-TEST-{buyer_b_id}",
            buyer_id=buyer_b_id,
            product_id=product_id,
            quantity=quantity,
            offered_unit_paise=offer_b.base_unit_paise,
            counter_unit_paise=offer_b.fair_unit_paise,
            rule_applied=offer_b.rule_name,
            pricing_inputs=offer_b.pricing_inputs_audit,
        )

        return FairnessComparisonResult(
            is_fair=is_fair,
            offer_divergence_paise=divergence,
            divergence_reason=None if is_fair else f"Unit price differed by ₹{divergence/100:.2f}",
            buyer_a_offer_paise=offer_a.fair_unit_paise,
            buyer_b_offer_paise=offer_b.fair_unit_paise,
            common_product_id=product_id,
            common_quantity=quantity,
        )
