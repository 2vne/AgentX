"""Integration tests for NegotiAgent FastAPI endpoints."""

import pytest
from fastapi.testclient import TestClient
from app.main import app
from app.store.db import Store


@pytest.fixture
def client(tmp_path, monkeypatch):
    test_db = tmp_path / "api_test.db"
    store = Store(test_db)
    from app.store.negotiagent_seed import seed_negotiagent_data
    seed_negotiagent_data(store, force=True)

    # Override get_store dependency in FastAPI app
    from app import deps
    app.dependency_overrides[deps.get_store] = lambda: store
    monkeypatch.setattr(deps, "get_store", lambda: store)

    with TestClient(app) as tc:
        yield tc, store

    app.dependency_overrides.clear()


def test_products_crud_api(client):
    tc, _ = client
    # 1. List
    r = tc.get("/api/products")
    assert r.status_code == 200
    products = r.json()
    assert len(products) >= 7

    # 2. Create
    new_prod = {
        "sku": "NEW-SRV-TEST",
        "name": "Test Blade Server",
        "category": "Enterprise Hardware",
        "cost_price_paise": 5000000,
        "selling_price_paise": 8000000,
        "available_inventory": 15,
        "description": "Integration test product",
        "min_margin_pct": 0.20,
        "max_discount_pct": 0.25,
        "is_bundle_eligible": True,
        "is_active": True,
    }
    r_create = tc.post("/api/products", json=new_prod)
    assert r_create.status_code == 201
    created = r_create.json()
    pid = created["id"]
    assert created["sku"] == "NEW-SRV-TEST"

    # 3. Update
    r_update = tc.put(f"/api/products/{pid}", json={"name": "Updated Blade Server"})
    assert r_update.status_code == 200
    assert r_update.json()["name"] == "Updated Blade Server"

    # 4. Inventory adjust
    r_adj = tc.post(f"/api/products/{pid}/inventory", json={"change_qty": 5, "reason": "RESTOCK"})
    assert r_adj.status_code == 200
    assert r_adj.json()["available_inventory"] == 20

    # 5. History
    r_hist = tc.get(f"/api/products/{pid}/history")
    assert r_hist.status_code == 200
    assert len(r_hist.json()) >= 2

    # 6. Delete
    r_del = tc.delete(f"/api/products/{pid}")
    assert r_del.status_code == 200


def test_policies_api(client):
    tc, _ = client
    r = tc.get("/api/policies")
    assert r.status_code == 200
    pols = r.json()
    assert "global" in pols
    assert "categories" in pols

    # Update category policy
    cat_payload = {
        "category": "Enterprise Hardware",
        "min_margin_pct": 0.22,
        "max_discount_pct": 0.20,
        "bundle_discount_cap_pct": 0.25,
        "volume_discount_threshold": 12,
        "volume_discount_pct": 0.09,
    }
    r_up = tc.put("/api/policies/category", json=cat_payload)
    assert r_up.status_code == 200
    assert r_up.json()["min_margin_pct"] == 0.22


def test_negotiation_flow_api(client):
    tc, _ = client
    # 1. Create negotiation
    r_create = tc.post("/api/negotiations", json={
        "buyer_id": "TEST-BUYER-API",
        "buyer_personality": "cooperative",
        "requested_items": [{"product_id": "HW-GPU-H100-80G", "quantity": 1}],
        "max_rounds": 10,
    })
    assert r_create.status_code == 201
    neg = r_create.json()
    nid = neg["id"]

    # 2. Submit offer
    r_offer = tc.post(f"/api/negotiations/{nid}/offer", json={
        "protocol_version": "1.0",
        "negotiation_id": nid,
        "round": 1,
        "buyer_id": "TEST-BUYER-API",
        "action": "MAKE_OFFER",
        "items": [{
            "product_id": "HW-GPU-H100-80G",
            "quantity": 1,
            "offered_unit_price": "3100000.00",
        }],
        "message": "We propose ₹31,00,000 for this compute node.",
    })
    assert r_offer.status_code == 200
    resp = r_offer.json()
    assert resp["decision"] in ("ACCEPT", "COUNTEROFFER")
    assert resp["policy_validation"]["valid"] is True

    # 3. Get negotiation state
    r_get = tc.get(f"/api/negotiations/{nid}")
    assert r_get.status_code == 200
    assert len(r_get.json()["rounds"]) >= 1


def test_simulation_run_api(client):
    tc, _ = client
    r_sim = tc.post("/api/simulations/run", json={
        "personality": "hard_bargainer",
        "product_skus": ["HW-SRV-2U-EPYC"],
        "quantities": [1],
    })
    assert r_sim.status_code == 200
    res = r_sim.json()
    assert res["personality"] == "hard_bargainer"
    assert res["rounds_count"] <= 10
    assert res["policy_violations_count"] == 0


def test_analytics_and_audit_api(client):
    tc, _ = client
    r_stats = tc.get("/api/analytics/overview")
    assert r_stats.status_code == 200
    data = r_stats.json()
    assert "total_negotiations" in data
    assert "deal_closure_rate" in data

    r_audit = tc.get("/api/audit")
    assert r_audit.status_code == 200
    assert isinstance(r_audit.json(), list)

