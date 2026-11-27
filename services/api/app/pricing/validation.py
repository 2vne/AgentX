"""Pricing validation utilities for NegotiAgent."""

from __future__ import annotations

from typing import Any
from .calculator import calculate_floor_price, calculate_profit_and_margin


def validate_offer(
    offered_unit_price_paise: int,
    cost_price_paise: int,
    base_price_paise: int,
    min_margin: float,
    max_discount: float,
    quantity: int,
) -> dict[str, Any]:
    """Validate whether an offered unit price satisfies all pricing constraints.
    
    Returns structured validation dictionary with individual checks.
    """
    min_selling_price = calculate_floor_price(
        cost_price_paise, base_price_paise, min_margin, max_discount
    )
    is_above_floor = offered_unit_price_paise >= min_selling_price
    
    total_revenue = offered_unit_price_paise * quantity
    total_cost = cost_price_paise * quantity
    profit_paise, margin_pct = calculate_profit_and_margin(total_cost, total_revenue)
    
    margin_respected = float(margin_pct) >= (min_margin - 0.0001)
    
    actual_discount = 0.0
    if base_price_paise > 0:
        actual_discount = max(0.0, (base_price_paise - offered_unit_price_paise) / base_price_paise)
    discount_respected = actual_discount <= (max_discount + 0.0001)
    
    return {
        "valid": is_above_floor and margin_respected and discount_respected,
        "is_above_floor": is_above_floor,
        "minimum_margin_respected": margin_respected,
        "maximum_discount_respected": discount_respected,
        "floor_unit_price_paise": min_selling_price,
        "offered_unit_price_paise": offered_unit_price_paise,
        "actual_margin_pct": float(margin_pct),
        "actual_discount_pct": round(actual_discount, 4),
        "profit_paise": profit_paise,
    }

