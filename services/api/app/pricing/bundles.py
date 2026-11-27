"""Bundle evaluation and profitability calculations for NegotiAgent."""

from __future__ import annotations

from decimal import Decimal
from typing import Any, NamedTuple
from .calculator import (
    calculate_floor_price,
    calculate_profit_and_margin,
)


class BundleEvaluation(NamedTuple):
    is_valid: bool
    total_cost_paise: int
    total_base_paise: int
    floor_bundle_paise: int
    proposed_bundle_paise: int
    profit_paise: int
    margin_pct: Decimal
    reason: str


def evaluate_bundle(
    items: list[dict[str, Any]],
    proposed_total_paise: int,
    bundle_discount_cap_pct: float = 0.20,
) -> BundleEvaluation:
    """Evaluate whether a proposed bundle deal satisfies all business constraints.
    
    Each item in items must contain:
    - cost_price_paise: int
    - selling_price_paise: int
    - quantity: int
    - min_margin: float | Decimal
    - max_discount: float | Decimal
    - is_bundle_eligible: bool
    """
    total_cost = 0
    total_base = 0
    total_min_margin_price = 0
    
    for item in items:
        qty = item["quantity"]
        cost = item["cost_price_paise"]
        base = item["selling_price_paise"]
        min_margin = item.get("min_margin", 0.15)
        max_discount = item.get("max_discount", 0.25)
        eligible = item.get("is_bundle_eligible", True)
        
        if not eligible and len(items) > 1:
            return BundleEvaluation(
                is_valid=False,
                total_cost_paise=0,
                total_base_paise=0,
                floor_bundle_paise=0,
                proposed_bundle_paise=proposed_total_paise,
                profit_paise=0,
                margin_pct=Decimal("0.0"),
                reason=f"Product {item.get('name', item.get('product_id'))} is not eligible for bundle discounts.",
            )
            
        floor_unit = calculate_floor_price(cost, base, min_margin, max_discount)
        total_cost += cost * qty
        total_base += base * qty
        total_min_margin_price += floor_unit * qty

    # The bundle floor is at least the sum of individual floor prices
    floor_bundle_paise = total_min_margin_price
    
    profit_paise, margin_pct = calculate_profit_and_margin(total_cost, proposed_total_paise)
    
    if proposed_total_paise < floor_bundle_paise:
        return BundleEvaluation(
            is_valid=False,
            total_cost_paise=total_cost,
            total_base_paise=total_base,
            floor_bundle_paise=floor_bundle_paise,
            proposed_bundle_paise=proposed_total_paise,
            profit_paise=profit_paise,
            margin_pct=margin_pct,
            reason=f"Proposed bundle price ₹{proposed_total_paise/100:.2f} is below minimum permissible floor ₹{floor_bundle_paise/100:.2f}",
        )
        
    return BundleEvaluation(
        is_valid=True,
        total_cost_paise=total_cost,
        total_base_paise=total_base,
        floor_bundle_paise=floor_bundle_paise,
        proposed_bundle_paise=proposed_total_paise,
        profit_paise=profit_paise,
        margin_pct=margin_pct,
        reason="Bundle satisfies all cost floor, minimum margin, and discount constraints.",
    )

