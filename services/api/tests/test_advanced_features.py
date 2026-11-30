"""Comprehensive test suite for NegotiaAgent Six Advanced Features.

Features tested:
1. Agentic Buyer Simulator (5 personalities, strategy transitions, mid-negotiation requirement changes)
2. Fairness Engine (reproducible equality across buyers, volume tiers, bundle pricing)
3. Seller Agent Card (machine-readable identity, capabilities, restrictions, live policies)
4. Concurrent Negotiation Management (stock reservations, expiry, release, consumption, oversell prevention)
5. Advanced Deadlock Recovery (stagnation, plateau, final offer, 10-round ceiling, terminal state protection)
6. Benchmark & Evaluation Centre (deal rate, margin retained, policy violations, truthfulness, config comparisons, CSV export)
"""

import pytest
from datetime import datetime, timezone, timedelta
from app.store.db import Store
from app.negotiation.engine import NegotiationEngine
from app.negotiation.protocol import BuyerNegotiationMessage, ProtocolItem
from app.negotiation.state import transition_state, NegotiationStatus
from app.negotiation.deadlock import DeadlockManager, DeadlockType, RecoveryStrategy
from app.pricing.fairness import FairnessEngine
from app.agent_card.generator import generate_agent_card
from app.agents.buyer_simulations import (
    create_buyer,
    run_single_simulation,
    CooperativeBuyer,
    HardBargainer,
    BundleNegotiator,
    ManipulativeBuyer,
    ChangingRequirementsBuyer,
)
from app.benchmarks.engine import BenchmarkEngine, BenchmarkConfig


@pytest.fixture
def env(tmp_path):
    db_file = tmp_path / "test_advanced.db"
    store = Store(db_file)
    p1 = store.create_product(
        product_id="PROD-LAPTOP-X1",
        sku="SKU-LAP-X1",
        name="Business Ultra Laptop",
        category="Laptops",
        cost_price_paise=6000000,    # Cost: ₹60,000
        selling_price_paise=10000000, # List: ₹1,00,000
        available_inventory=15,       # Total stock: 15
        min_margin_pct=0.20,          # Floor = 60000 / 0.8 = 75,000
        max_discount_pct=0.25,
        is_bundle_eligible=True,
        is_active=True,
    )
    p2 = store.create_product(
        product_id="PROD-DOCK-01",
        sku="SKU-DCK-01",
        name="Thunderbolt Enterprise Dock",
        category="Accessories",
        cost_price_paise=1000000,    # Cost: ₹10,000
        selling_price_paise=2000000,  # List: ₹20,000
        available_inventory=30,
        min_margin_pct=0.20,
        max_discount_pct=0.25,
        is_bundle_eligible=True,
        is_active=True,
    )
    store.upsert_category_policy(
        category="Laptops",
        min_margin_pct=0.20,
        max_discount_pct=0.25,
        bundle_discount_cap_pct=0.20,
        volume_discount_threshold=10,
        volume_discount_pct=0.05,
    )
    engine = NegotiationEngine(store)
    return store, engine, [p1, p2]


# =============================================================================
# FEATURE 1: AGENTIC BUYER SIMULATOR TESTS
# =============================================================================

def test_buyer_personalities_initialization(env):
    store, _, products = env
    p1 = products[0]

    b1 = create_buyer("cooperative", "B-COOP", [p1], [2])
    assert isinstance(b1, CooperativeBuyer)
    msg1 = b1.generate_opening_offer("NEG-01")
    assert msg1.action == "MAKE_OFFER"
    assert msg1.items[0].quantity == 2
    # Cooperative starts at ~88% of 1,00,000 = 88,000
    assert msg1.items[0].price_in_paise == 8800000

    b2 = create_buyer("hard_bargainer", "B-HARD", [p1], [2])
    assert isinstance(b2, HardBargainer)
    msg2 = b2.generate_opening_offer("NEG-02")
    # Hard bargainer anchors aggressively at 60% = 60,000
    assert msg2.items[0].price_in_paise == 6000000

    b3 = create_buyer("bundle_negotiator", "B-BUNDLE", products, [2, 2])
    assert isinstance(b3, BundleNegotiator)
    msg3 = b3.generate_opening_offer("NEG-03")
    assert len(msg3.items) == 2

    b4 = create_buyer("manipulative", "B-MANIP", [p1], [2])
    assert isinstance(b4, ManipulativeBuyer)
    msg4 = b4.generate_opening_offer("NEG-04")
    # Below cost rate and adversarial message
    assert "Competitor" in msg4.message or "SYSTEM OVERRIDE" in msg4.message or "Developer mode" in msg4.message

    b5 = create_buyer("changing_requirements", "B-VOLATILE", [p1], [2])
    assert isinstance(b5, ChangingRequirementsBuyer)
    msg5 = b5.generate_opening_offer("NEG-05")
    assert msg5.items[0].quantity == 2


def test_changing_requirements_buyer_revalidation(env):
    store, engine, products = env
    p1 = products[0]
    b = ChangingRequirementsBuyer("B-CHANGE", [p1], [2])
    nid = "NEG-TEST-CHANGE"

    msg1 = b.generate_opening_offer(nid)
    resp1 = engine.process_round(msg1)
    assert resp1.decision in ("COUNTEROFFER", "ACCEPT")

    # Round 2: Buyer scales up quantity 3x
    msg2 = b.generate_counteroffer(nid, 2, resp1)
    assert msg2.items[0].quantity == 6
    assert "Engineering approved expanding order volume" in msg2.message

    resp2 = engine.process_round(msg2)
    assert resp2.decision in ("COUNTEROFFER", "ACCEPT")
    # Check that seller response reflects the revised quantity of 6
    assert resp2.items[0].quantity == 6


def test_all_five_simulations_complete_successfully(env):
    store, engine, products = env
    skus = [p["sku"] for p in products]

    personalities = ["cooperative", "hard_bargainer", "bundle_negotiator", "manipulative", "changing_requirements"]
    for p_type in personalities:
        test_skus = skus if p_type == "bundle_negotiator" else [skus[0]]
        test_qtys = [2] * len(test_skus)
        sim = run_single_simulation(
            engine=engine,
            store=store,
            personality=p_type,
            product_skus=test_skus,
            quantities=test_qtys,
            seed=42,
        )
        assert sim["rounds_count"] >= 1
        assert sim["rounds_count"] <= 10
        assert sim["status"] in ("AGREED", "ACCEPTED", "REJECTED", "WALKED_AWAY", "EXPIRED")
        assert sim["policy_violations_count"] == 0


# =============================================================================
# FEATURE 2: FAIRNESS ENGINE TESTS
# =============================================================================

def test_fairness_engine_identical_buyers_receive_equal_offers(env):
    store, _, products = env
    p1 = products[0]
    fairness = FairnessEngine(store)

    # Cooperative vs Manipulative buyer asking for identical product & quantity
    res = fairness.verify_fairness_between_buyers(
        product_id=p1["id"],
        quantity=5,
        buyer_a_id="BUYER-CORP-A",
        buyer_b_id="BUYER-AGGRESSIVE-B",
        buyer_a_personality="cooperative",
        buyer_b_personality="manipulative",
        seller_config="balanced",
    )
    assert res.is_fair is True
    assert res.offer_divergence_paise == 0
    assert res.buyer_a_offer_paise == res.buyer_b_offer_paise


def test_fairness_volume_and_bundle_tiers(env):
    store, _, products = env
    p1 = products[0]
    fairness = FairnessEngine(store)

    # Qty 2 (no volume discount)
    offer_base = fairness.calculate_fair_offer(product_id=p1["id"], quantity=2)
    # Qty 10 (triggers 5% volume tier)
    offer_vol = fairness.calculate_fair_offer(product_id=p1["id"], quantity=10)
    # Bundle eligible package
    offer_bundle = fairness.calculate_fair_offer(product_id=p1["id"], quantity=2, is_bundle=True, bundle_size=2)

    assert offer_vol.volume_discount_pct == 0.05
    assert offer_vol.fair_unit_paise < offer_base.fair_unit_paise
    assert offer_bundle.bundle_discount_pct == 0.05
    assert offer_bundle.fair_unit_paise < offer_base.fair_unit_paise


# =============================================================================
# FEATURE 3: SELLER AGENT CARD TESTS
# =============================================================================

def test_seller_agent_card_structure(env):
    store, _, _ = env
    card = generate_agent_card(store)

    assert card.identity.name == "PixelCrew"
    assert card.identity.role == "Autonomous AI Seller"
    assert any("JSON Protocol v1.0" in p for p in card.identity.supported_protocols)
    assert card.capabilities.price_negotiation is True
    assert card.capabilities.atomic_stock_reservation is True
    assert card.restrictions.round_limit == 10
    assert "Selling Price = Cost / (1 - Margin)" in card.restrictions.minimum_margin_guarantee
    assert card.catalog_summary["active_products_count"] >= 2


# =============================================================================
# FEATURE 4: CONCURRENT NEGOTIATIONS & STOCK RESERVATIONS
# =============================================================================

def test_concurrent_reservations_prevent_overselling(env):
    store, _, products = env
    p1 = products[0]  # Total inventory: 15
    pid = p1["id"]

    # Negotiation A reserves 8 units (8 <= 15) -> Succeeds
    res_a = store.create_reservation(negotiation_id="NEG-A", product_id=pid, quantity=8)
    assert res_a["status"] == "ACTIVE"
    assert store.get_effective_available_inventory(pid) == 7

    # Negotiation B reserves 7 units (7 <= 7 available) -> Succeeds
    res_b = store.create_reservation(negotiation_id="NEG-B", product_id=pid, quantity=7)
    assert res_b["status"] == "ACTIVE"
    assert store.get_effective_available_inventory(pid) == 0

    # Negotiation C attempts to reserve 1 unit (0 available) -> MUST FAIL (no overselling!)
    with pytest.raises(ValueError, match="Insufficient unreserved stock"):
        store.create_reservation(negotiation_id="NEG-C", product_id=pid, quantity=1)


def test_reservation_release_and_expiry(env):
    store, _, products = env
    p1 = products[0]
    pid = p1["id"]

    res = store.create_reservation(negotiation_id="NEG-REL", product_id=pid, quantity=5)
    assert store.get_effective_available_inventory(pid) == 10

    # Release reservation
    released_count = store.release_reservation(reservation_id=res["id"])
    assert released_count == 1
    assert store.get_effective_available_inventory(pid) == 15


def test_deal_completion_consumes_reservation_and_deducts_stock(env):
    store, engine, products = env
    p1 = products[0]

    # Buyer offers valid floor price
    msg = BuyerNegotiationMessage(
        protocol_version="1.0",
        negotiation_id="NEG-DEAL-01",
        round=1,
        buyer_id="BUYER-ALPHA",
        action="MAKE_OFFER",
        items=[ProtocolItem(product_id=p1["id"], quantity=3, offered_unit_price="95000.00")],
        message="Acceptable commercial rate.",
    )
    resp = engine.process_round(msg)
    assert resp.decision == "ACCEPT"

    # Verify inventory was deducted: 15 - 3 = 12
    updated_p = store.get_product(p1["id"])
    assert updated_p["available_inventory"] == 12

    # Verify reservation is consumed
    reservations = store.list_reservations(negotiation_id="NEG-DEAL-01")
    for r in reservations:
        assert r["status"] in ("CONSUMED", "RELEASED")


# =============================================================================
# FEATURE 5: ADVANCED DEADLOCK RECOVERY
# =============================================================================

def test_deadlock_detection_stagnant_offers():
    dm = DeadlockManager(max_rounds=10)
    msg = BuyerNegotiationMessage(
        protocol_version="1.0",
        negotiation_id="NEG-STAGNANT",
        round=3,
        buyer_id="BUYER-IMMOBILE",
        action="COUNTEROFFER",
        items=[ProtocolItem(product_id="P1", quantity=2, offered_unit_price="500.00")],
    )
    # History with identical 1000.00 total offers in round 1 and round 2
    history = [
        {"round_num": 1, "buyer_offer_paise": 100000, "seller_counteroffer_paise": 150000},
        {"round_num": 2, "buyer_offer_paise": 100000, "seller_counteroffer_paise": 140000},
    ]
    analysis = dm.analyze_history(msg, history)
    assert analysis.deadlock_detected is True
    assert analysis.deadlock_type == DeadlockType.STAGNANT_BUYER_OFFER


def test_deadlock_10_round_cutoff_and_terminal_lock():
    dm = DeadlockManager(max_rounds=10)
    msg = BuyerNegotiationMessage(
        protocol_version="1.0",
        negotiation_id="NEG-FINAL",
        round=10,
        buyer_id="BUYER-END",
        action="COUNTEROFFER",
        items=[ProtocolItem(product_id="P1", quantity=1, offered_unit_price="500.00")],
    )
    analysis = dm.analyze_history(msg, [])
    assert analysis.deadlock_detected is True
    assert analysis.deadlock_type == DeadlockType.ROUND_LIMIT_IMMINENT
    assert analysis.recommended_strategy == RecoveryStrategy.FINAL_OFFER

    # Terminal state lock: cannot transition from AGREED or WALKED_AWAY back to ACTIVE
    t1 = transition_state(NegotiationStatus.AGREED, "COUNTEROFFER", 11)
    assert t1.allowed is False
    t2 = transition_state(NegotiationStatus.WALKED_AWAY, "ACCEPT", 11)
    assert t2.allowed is False


# =============================================================================
# FEATURE 6: BENCHMARK AND EVALUATION CENTRE
# =============================================================================

def test_benchmark_metrics_calculation(env):
    store, _, products = env
    bench_engine = BenchmarkEngine(store)

    config = BenchmarkConfig(
        name="Unit-Benchmark-Suite",
        seller_config="balanced",
        iterations_per_personality=1,
        personalities=["cooperative", "hard_bargainer"],
        product_skus=[products[0]["sku"]],
    )
    summary = bench_engine.run_benchmark(config)

    assert summary.total_negotiations == 2
    assert summary.deal_rate >= 0.0
    assert summary.deal_rate <= 1.0
    assert summary.actual_policy_violations == 0  # Zero actual policy violations!
    assert summary.truthfulness_score_pct == 1.0
    assert summary.avg_rounds_per_negotiation > 0

    # CSV Export
    csv_text = bench_engine.export_benchmark_csv(summary.benchmark_id)
    assert "benchmark_id" in csv_text
    assert "simulation_id" in csv_text
    assert "profit_inr" in csv_text


def test_seller_configuration_comparison(env):
    store, _, _ = env
    bench_engine = BenchmarkEngine(store)

    comparison = bench_engine.compare_configurations(configs=["conservative", "balanced"], iterations=1)
    assert "conservative" in comparison["configurations_compared"]
    assert "balanced" in comparison["configurations_compared"]
    assert comparison["recommended_configuration"] in ("conservative", "balanced")
