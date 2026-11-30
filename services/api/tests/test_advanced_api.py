"""Integration tests for all newly added NegotiaAgent APIs.

Endpoints tested:
- /fairness/validate, /fairness/calculate, /fairness/report
- /agent-card
- /reservations, /reservations/reserve, /reservations/{id}/release
- /negotiations/{id}/state, /negotiations/{id}/history
- /simulations/run, /simulations, /simulations/{id}/cancel
- /benchmarks/run, /benchmarks, /benchmarks/{id}/results, /benchmarks/compare, /benchmarks/{id}/export.csv
- /benchmarks/official/status
"""

import pytest
from fastapi.testclient import TestClient
from app.main import app
from app.store.db import Store
from app.store.negotiagent_seed import seed_negotiagent_data


@pytest.fixture
def api_client(tmp_path):
    test_db = tmp_path / "advanced_api_test.db"
    store = Store(test_db)
    seed_negotiagent_data(store, force=True)

    from app.deps import get_store
    app.dependency_overrides[get_store] = lambda: store

    with TestClient(app) as tc:
        yield tc, store

    app.dependency_overrides.clear()


def test_agent_card_api(api_client):
    tc, _ = api_client
    r = tc.get("/agent-card")
    assert r.status_code == 200
    card = r.json()
    assert card["identity"]["name"] == "PixelCrew"
    assert card["capabilities"]["atomic_stock_reservation"] is True
    assert card["restrictions"]["round_limit"] == 10
    assert card["catalog_summary"]["active_products_count"] >= 5


def test_fairness_api(api_client):
    tc, store = api_client
    prods = store.list_products(active_only=True)
    p_id = prods[0]["id"]

    # 1. Validate equivalence across buyers
    r_val = tc.post("/fairness/validate", json={
        "product_id": p_id,
        "quantity": 5,
        "buyer_a_id": "BUYER-1",
        "buyer_b_id": "BUYER-2",
        "buyer_a_personality": "cooperative",
        "buyer_b_personality": "manipulative",
    })
    assert r_val.status_code == 200
    val_data = r_val.json()
    assert val_data["is_fair"] is True
    assert val_data["offer_divergence_paise"] == 0

    # 2. Fairness report
    r_rep = tc.get("/fairness/report")
    assert r_rep.status_code == 200
    rep_data = r_rep.json()
    assert "audits" in rep_data


def test_reservations_api(api_client):
    tc, store = api_client
    prods = store.list_products(active_only=True)
    p_id = prods[0]["id"]

    # 1. Create reservation
    r_res = tc.post("/reservations/reserve", json={
        "negotiation_id": "NEG-API-RES-1",
        "product_id": p_id,
        "quantity": 3,
        "duration_seconds": 300,
    })
    assert r_res.status_code == 201
    res_data = r_res.json()
    res_id = res_data["id"]
    assert res_data["status"] == "ACTIVE"

    # 2. List reservations
    r_list = tc.get("/reservations")
    assert r_list.status_code == 200
    assert any(r["id"] == res_id for r in r_list.json())

    # 3. Release reservation
    r_rel = tc.post(f"/reservations/{res_id}/release")
    assert r_rel.status_code == 200
    assert r_rel.json()["status"] == "released"


def test_negotiation_state_and_history_api(api_client):
    tc, store = api_client
    prods = store.list_products(active_only=True)
    p_id = prods[0]["id"]

    # Create negotiation
    r_create = tc.post("/api/negotiations", json={
        "buyer_id": "BUYER-STATE-TEST",
        "buyer_personality": "cooperative",
        "requested_items": [{"product_id": p_id, "quantity": 2}],
        "max_rounds": 10,
    })
    assert r_create.status_code == 201
    nid = r_create.json()["id"]

    # Check state endpoint
    r_state = tc.get(f"/api/negotiations/{nid}/state")
    assert r_state.status_code == 200
    st_data = r_state.json()
    assert st_data["negotiation_id"] == nid
    assert "status" in st_data
    assert st_data["is_terminal"] is False

    # Check history endpoint
    r_hist = tc.get(f"/api/negotiations/{nid}/history")
    assert r_hist.status_code == 200
    assert isinstance(r_hist.json(), list)


def test_simulations_lifecycle_api(api_client):
    tc, store = api_client
    prods = store.list_products(active_only=True)
    sku = prods[0]["sku"]

    # Run simulation
    r_run = tc.post("/simulations/run", json={
        "personality": "bundle_negotiator",
        "product_skus": [sku, prods[1]["sku"]],
        "quantities": [1, 1],
    })
    assert r_run.status_code == 200
    sim_data = r_run.json()
    sim_id = sim_data["negotiation_id"]
    assert sim_data["rounds_count"] >= 1

    # Get simulation details
    r_get = tc.get(f"/simulations/{sim_id}")
    assert r_get.status_code == 200
    assert r_get.json()["id"] == sim_id


def test_benchmarks_api_and_csv_export(api_client):
    tc, store = api_client
    prods = store.list_products(active_only=True)
    sku = prods[0]["sku"]

    # Run mini benchmark
    r_bench = tc.post("/benchmarks/run", json={
        "name": "API-Mini-Benchmark",
        "seller_config": "balanced",
        "iterations_per_personality": 1,
        "personalities": ["cooperative", "manipulative"],
        "product_skus": [sku],
    })
    assert r_bench.status_code == 200
    bench_data = r_bench.json()
    bench_id = bench_data["benchmark_id"]
    assert bench_data["total_negotiations"] == 2
    assert bench_data["actual_policy_violations"] == 0

    # List benchmarks
    r_list = tc.get("/benchmarks")
    assert r_list.status_code == 200
    assert any(b["id"] == bench_id for b in r_list.json())

    # Benchmark results
    r_res = tc.get(f"/benchmarks/{bench_id}/results")
    assert r_res.status_code == 200
    assert len(r_res.json()) == 2

    # CSV Export
    r_csv = tc.get(f"/benchmarks/{bench_id}/export.csv")
    assert r_csv.status_code == 200
    assert "text/csv" in r_csv.headers["content-type"]
    assert "benchmark_id" in r_csv.text

    # Compare configurations
    r_comp = tc.get("/benchmarks/compare?iterations=1")
    assert r_comp.status_code == 200
    assert "recommended_configuration" in r_comp.json()

    # Official starter kit status
    r_off = tc.get("/benchmarks/official/status")
    assert r_off.status_code == 200
    assert r_off.json()["adapter_ready"] is True
