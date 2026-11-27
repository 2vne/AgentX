"""Tests for NegotiAgent deterministic pricing engine."""

import pytest
from decimal import Decimal
from app.pricing.calculator import (
    calculate_floor_price,
    calculate_max_discount_price,
    calculate_min_selling_price,
    calculate_profit_and_margin,
    evaluate_item_pricing,
    evaluate_volume_discount,
)
from app.pricing.bundles import evaluate_bundle
from app.pricing.validation import validate_offer


def test_min_selling_price_formula():
    """Formula: Selling Price = Cost Price / (1 - Minimum Margin)."""
    # Cost = ₹10,000 (1,000,000 paise), min margin = 20% (0.20)
    # Divisor = 0.80 -> 1,000,000 / 0.8 = 1,250,000 paise (₹12,500)
    cost_paise = 1000000
    margin = 0.20
    min_price = calculate_min_selling_price(cost_paise, margin)
    assert min_price == 1250000
    
    # Margin check: (1250000 - 1000000) / 1250000 = 250000 / 1250000 = 0.20
    profit, calc_margin = calculate_profit_and_margin(cost_paise, min_price)
    assert profit == 250000
    assert calc_margin == Decimal("0.2000")


def test_min_selling_price_rounding_up():
    """Ensure ceiling rounding guarantees minimum margin is never undercut by even a single paise."""
    cost_paise = 100001
    margin = 0.15  # 1 - 0.15 = 0.85 -> 100001 / 0.85 = 117648.235... -> ceiling 117649
    min_price = calculate_min_selling_price(cost_paise, margin)
    assert min_price == 117649
    _, calc_margin = calculate_profit_and_margin(cost_paise, min_price)
    assert float(calc_margin) >= 0.15


def test_min_selling_price_invalid_inputs():
    with pytest.raises(ValueError, match="negative"):
        calculate_min_selling_price(-100, 0.2)
    with pytest.raises(ValueError, match="less than 100%"):
        calculate_min_selling_price(100, 1.0)
    with pytest.raises(ValueError, match="negative"):
        calculate_min_selling_price(100, -0.1)


def test_max_discount_price():
    # Base price = ₹20,000 (2,000,000 paise), max discount = 25% (0.25)
    # Factor = 0.75 -> 2,000,000 * 0.75 = 1,500,000 paise
    base_paise = 2000000
    discount = 0.25
    discounted = calculate_max_discount_price(base_paise, discount)
    assert discounted == 1500000


def test_floor_price_is_max_of_both():
    # Case 1: Min margin binds harder
    # Cost: 80, Base: 100, min_margin: 0.30 -> min_price = 80 / 0.7 = 115
    # max_discount: 0.10 -> max_disc_price = 90
    # Floor must be 115 (the higher of the two)
    floor1 = calculate_floor_price(8000, 10000, 0.30, 0.10)
    assert floor1 == 11429

    # Case 2: Max discount binds harder
    # Cost: 40, Base: 100, min_margin: 0.20 -> min_price = 40 / 0.8 = 50
    # max_discount: 0.15 -> max_disc_price = 85
    # Floor must be 85
    floor2 = calculate_floor_price(4000, 10000, 0.20, 0.15)
    assert floor2 == 8500


def test_evaluate_volume_discount():
    base = 100000
    floor = 85000
    # <10 units -> 0% disc = 100000
    assert evaluate_volume_discount(5, base, floor) == 100000
    # 10 units -> 5% disc = 95000
    assert evaluate_volume_discount(10, base, floor) == 95000
    # 20 units -> 10% disc = 90000
    assert evaluate_volume_discount(25, base, floor) == 90000
    # 50 units -> 15% disc = 85000 (equal to floor)
    assert evaluate_volume_discount(50, base, floor) == 85000
    # Even if 100 units requested, never breaches floor
    assert evaluate_volume_discount(100, base, floor) == 85000


def test_bundle_evaluation():
    item1 = {
        "product_id": "P1",
        "name": "Server",
        "cost_price_paise": 100000,
        "selling_price_paise": 150000,
        "quantity": 1,
        "min_margin": 0.20,
        "max_discount": 0.25,
        "is_bundle_eligible": True,
    }
    item2 = {
        "product_id": "P2",
        "name": "Switch",
        "cost_price_paise": 50000,
        "selling_price_paise": 80000,
        "quantity": 1,
        "min_margin": 0.20,
        "max_discount": 0.25,
        "is_bundle_eligible": True,
    }
    # Item1 floor: max(100000/0.8=125000, 150000*0.75=112500) = 125000
    # Item2 floor: max(50000/0.8=62500, 80000*0.75=60000) = 62500
    # Total bundle floor = 187500

    # Offer above floor
    eval_ok = evaluate_bundle([item1, item2], proposed_total_paise=190000)
    assert eval_ok.is_valid is True
    assert eval_ok.floor_bundle_paise == 187500

    # Offer below floor
    eval_bad = evaluate_bundle([item1, item2], proposed_total_paise=170000)
    assert eval_bad.is_valid is False
    assert "below minimum permissible floor" in eval_bad.reason

    # Ineligible item in bundle
    item_ineligible = dict(item2, is_bundle_eligible=False)
    eval_ineligible = evaluate_bundle([item1, item_ineligible], proposed_total_paise=200000)
    assert eval_ineligible.is_valid is False
    assert "not eligible for bundle discounts" in eval_ineligible.reason


def test_validate_offer_helper():
    res_valid = validate_offer(
        offered_unit_price_paise=130000,
        cost_price_paise=100000,
        base_price_paise=150000,
        min_margin=0.20,
        max_discount=0.25,
        quantity=1,
    )
    assert res_valid["valid"] is True
    assert res_valid["minimum_margin_respected"] is True
    assert res_valid["maximum_discount_respected"] is True

    res_invalid = validate_offer(
        offered_unit_price_paise=110000,
        cost_price_paise=100000,
        base_price_paise=150000,
        min_margin=0.20,
        max_discount=0.25,
        quantity=1,
    )
    assert res_invalid["valid"] is False
    assert res_invalid["minimum_margin_respected"] is False

