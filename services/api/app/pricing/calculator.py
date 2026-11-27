"""Deterministic pricing engine for NegotiAgent (AgentX Challenge).

Guarantees:
1. Currency is stored and calculated in integer minor units (paise/cents) or Decimal.
   Floating point arithmetic is NEVER used for monetary values to prevent precision loss.
2. Minimum selling price = Cost Price / (1 - Minimum Margin).
3. Maximum discount constraint: Selling Price >= Base Price * (1 - Max Discount).
4. Volume discount calculation based on verified tier schedules.
5. All calculations are pure, deterministic, and independently testable.
"""

from __future__ import annotations

from decimal import Decimal, ROUND_HALF_UP, ROUND_CEILING, ROUND_FLOOR
from typing import NamedTuple


class PriceEvaluation(NamedTuple):
    base_unit_price_paise: int
    cost_unit_price_paise: int
    min_permitted_unit_price_paise: int
    max_discount_unit_price_paise: int
    floor_unit_price_paise: int
    quantity: int
    total_cost_paise: int
    min_total_permitted_paise: int


def calculate_min_selling_price(cost_price_paise: int, min_margin: float | Decimal) -> int:
    """Calculate the minimum permitted selling price in paise to guarantee min_margin.
    
    Formula:
        Selling Price = Cost Price / (1 - Minimum Margin)
    We round UP (ceil) to ensure the margin is strictly preserved.
    """
    if cost_price_paise < 0:
        raise ValueError("Cost price cannot be negative")
    
    margin_dec = Decimal(str(min_margin))
    if margin_dec >= Decimal("1.0"):
        raise ValueError("Minimum margin must be less than 100% (1.0)")
    if margin_dec < Decimal("0.0"):
        raise ValueError("Minimum margin cannot be negative")
        
    divisor = Decimal("1.0") - margin_dec
    if divisor == Decimal("0.0"):
        raise ZeroDivisionError("Cannot calculate price with 100% margin requirement")
        
    cost_dec = Decimal(cost_price_paise)
    min_price = (cost_dec / divisor).quantize(Decimal("1"), rounding=ROUND_CEILING)
    return int(min_price)


def calculate_max_discount_price(base_price_paise: int, max_discount: float | Decimal) -> int:
    """Calculate the lowest price permitted by the maximum discount rule.
    
    Formula:
        Discounted Price = Base Price * (1 - Max Discount)
    We round UP (ceil) to ensure discount does not exceed max_discount.
    """
    if base_price_paise < 0:
        raise ValueError("Base price cannot be negative")
        
    discount_dec = Decimal(str(max_discount))
    if discount_dec > Decimal("1.0") or discount_dec < Decimal("0.0"):
        raise ValueError("Max discount must be between 0.0 and 1.0")
        
    factor = Decimal("1.0") - discount_dec
    base_dec = Decimal(base_price_paise)
    discounted_price = (base_dec * factor).quantize(Decimal("1"), rounding=ROUND_CEILING)
    return int(discounted_price)


def calculate_floor_price(
    cost_price_paise: int,
    base_price_paise: int,
    min_margin: float | Decimal,
    max_discount: float | Decimal,
) -> int:
    """The authoritative floor price is the maximum of:
    1. Cost / (1 - min_margin)
    2. Base * (1 - max_discount)
    
    This ensures BOTH the minimum margin and the maximum discount policies are respected.
    """
    min_margin_price = calculate_min_selling_price(cost_price_paise, min_margin)
    max_discount_price = calculate_max_discount_price(base_price_paise, max_discount)
    return max(min_margin_price, max_discount_price)


def calculate_profit_and_margin(cost_paise: int, revenue_paise: int) -> tuple[int, Decimal]:
    """Calculate gross profit in paise and profit margin percentage as a Decimal between 0 and 1.
    
    Profit = Revenue - Cost
    Margin = Profit / Revenue (if Revenue > 0 else 0)
    """
    profit_paise = revenue_paise - cost_paise
    if revenue_paise <= 0:
        return profit_paise, Decimal("0.0")
        
    margin = (Decimal(profit_paise) / Decimal(revenue_paise)).quantize(
        Decimal("0.0001"), rounding=ROUND_HALF_UP
    )
    return profit_paise, margin


def evaluate_volume_discount(
    quantity: int,
    base_price_paise: int,
    floor_price_paise: int,
    volume_tiers: list[tuple[int, float]] | None = None,
) -> int:
    """Calculate recommended unit price based on purchase volume while never breaching floor_price.
    
    volume_tiers: list of (min_quantity, discount_pct) sorted by min_quantity descending.
    Default tiers:
    - 50+ units: 15% discount
    - 20+ units: 10% discount
    - 10+ units: 5% discount
    - <10 units: 0% discount
    """
    if volume_tiers is None:
        volume_tiers = [
            (50, 0.15),
            (20, 0.10),
            (10, 0.05),
        ]
        
    discount_pct = 0.0
    for min_qty, pct in sorted(volume_tiers, key=lambda t: t[0], reverse=True):
        if quantity >= min_qty:
            discount_pct = pct
            break
            
    raw_discounted = calculate_max_discount_price(base_price_paise, discount_pct)
    # Strictly bound by the floor price
    return max(raw_discounted, floor_price_paise)


def evaluate_item_pricing(
    cost_price_paise: int,
    base_price_paise: int,
    min_margin: float | Decimal,
    max_discount: float | Decimal,
    quantity: int,
) -> PriceEvaluation:
    """Comprehensive pricing evaluation for an item and quantity."""
    min_unit = calculate_min_selling_price(cost_price_paise, min_margin)
    max_disc_unit = calculate_max_discount_price(base_price_paise, max_discount)
    floor_unit = max(min_unit, max_disc_unit)
    
    return PriceEvaluation(
        base_unit_price_paise=base_price_paise,
        cost_unit_price_paise=cost_price_paise,
        min_permitted_unit_price_paise=min_unit,
        max_discount_unit_price_paise=max_disc_unit,
        floor_unit_price_paise=floor_unit,
        quantity=quantity,
        total_cost_paise=cost_price_paise * quantity,
        min_total_permitted_paise=floor_unit * quantity,
    )

