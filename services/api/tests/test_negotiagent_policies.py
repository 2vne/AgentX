"""Tests for NegotiAgent business policy engine and atomic inventory."""

import pytest
from app.store.db import Store
from app.policies.engine import BusinessPolicyEngine


@pytest.fixture
def test_store(tmp_path):
    db_file = tmp_path / "test_store.db"
    store = Store(db_file)
    # Create test product with 10 units
    store.create_product(
        product_id="TEST-PROD-01",
        sku="SKU-TEST-01",
        name="Enterprise Router X",
        category="Enterprise Hardware",
        cost_price_paise=8000000,    # ₹80,000 cost
        selling_price_paise=12000000, # ₹1,20,000 list price
        available_inventory=10,
        min_margin_pct=0.20,
        max_discount_pct=0.25,
        is_bundle_eligible=True,
        is_active=True,
    )
    return store


def test_policy_validates_acceptable_offer(test_store):
    engine = BusinessPolicyEngine(test_store)
    # Floor: max(80000/0.8=100000, 120000*0.75=90000) = ₹1,00,000 (10000000 paise)
    res = engine.validate_negotiation_action(
        current_round=1,
        items=[{
            "product_id": "TEST-PROD-01",
            "quantity": 2,
            "offered_unit_price_paise": 11000000, # ₹1,10,000
        }],
        proposed_decision="COUNTEROFFER",
    )
    assert res.valid is True
    assert res.margin_respected is True
    assert res.inventory_available is True
    assert res.round_limit_respected is True
    assert len(res.violations) == 0


def test_policy_rejects_insufficient_stock(test_store):
    engine = BusinessPolicyEngine(test_store)
    # Requested 25 units when only 10 are in stock
    res = engine.validate_negotiation_action(
        current_round=1,
        items=[{
            "product_id": "TEST-PROD-01",
            "quantity": 25,
            "offered_unit_price_paise": 11000000,
        }],
        proposed_decision="ACCEPT",
    )
    assert res.valid is False
    assert res.inventory_available is False
    assert any("exceeds available stock" in v for v in res.violations)


def test_policy_rejects_below_margin_offer(test_store):
    engine = BusinessPolicyEngine(test_store)
    # Offered ₹95,000 (below ₹1,00,000 floor)
    res = engine.validate_negotiation_action(
        current_round=1,
        items=[{
            "product_id": "TEST-PROD-01",
            "quantity": 2,
            "offered_unit_price_paise": 9500000,
        }],
        proposed_decision="ACCEPT",
    )
    assert res.valid is False
    assert res.margin_respected is False
    assert any("breaches floor price" in v for v in res.violations)


def test_policy_enforces_strict_10_rounds_limit(test_store):
    engine = BusinessPolicyEngine(test_store)
    # Round 11 must be rejected
    res = engine.validate_negotiation_action(
        current_round=11,
        items=[{
            "product_id": "TEST-PROD-01",
            "quantity": 1,
            "offered_unit_price_paise": 11500000,
        }],
        proposed_decision="COUNTEROFFER",
        max_rounds=10,
    )
    assert res.valid is False
    assert res.round_limit_respected is False
    assert any("exceeded maximum 10 rounds" in v for v in res.violations)


def test_atomic_inventory_deduction_prevents_overselling(test_store):
    # Initial stock is 10
    prod = test_store.get_product("TEST-PROD-01")
    assert prod["available_inventory"] == 10

    # Deduct 6
    ok = test_store.deduct_inventory_atomic([("TEST-PROD-01", 6)], reference_id="DEAL-1")
    assert ok is True
    prod = test_store.get_product("TEST-PROD-01")
    assert prod["available_inventory"] == 4

    # Attempt to deduct 5 more (only 4 remain) -> MUST fail and raise ValueError
    with pytest.raises(ValueError, match="Insufficient inventory"):
        test_store.deduct_inventory_atomic([("TEST-PROD-01", 5)], reference_id="DEAL-2")

    # Inventory remains untouched at 4
    prod = test_store.get_product("TEST-PROD-01")
    assert prod["available_inventory"] == 4

