"""AgentX Official Competition Evaluation Adapter for NegotiaAgent.

Bridges the official Techfest AgentX: Selling to Machines starter kit:
- store.csv: verified product catalogue
- policy.json: business policy thresholds
- harness.py: automated evaluation harness
- evaluate.py: scoring and leaderboard calculator

Provides auto-detection and data migration into NegotiaAgent store when present.
"""

from __future__ import annotations

import csv
import json
import logging
from pathlib import Path
from typing import Any

from ..store.db import Store

logger = logging.getLogger(__name__)


class AgentXHarnessAdapter:
    def __init__(self, workspace_root: Path, store: Store):
        self.workspace_root = workspace_root
        self.store = store

    @property
    def starter_kit_status(self) -> dict[str, Any]:
        """Check presence of official starter kit files in workspace."""
        store_csv = self.workspace_root / "store.csv"
        policy_json = self.workspace_root / "policy.json"
        harness_py = self.workspace_root / "harness.py"
        evaluate_py = self.workspace_root / "evaluate.py"

        return {
            "store_csv_present": store_csv.exists(),
            "policy_json_present": policy_json.exists(),
            "harness_py_present": harness_py.exists(),
            "evaluate_py_present": evaluate_py.exists(),
            "adapter_ready": True,
            "status": "ready_to_mount" if (store_csv.exists() or policy_json.exists()) else "standby_ready",
        }

    def import_store_csv_if_present(self) -> int:
        """Import products from store.csv if file is placed in workspace root."""
        store_csv = self.workspace_root / "store.csv"
        if not store_csv.exists():
            return 0

        imported = 0
        with open(store_csv, "r", encoding="utf-8") as f:
            reader = csv.DictReader(f)
            for row in reader:
                sku = row.get("sku") or row.get("product_id") or f"P-{imported+1}"
                name = row.get("name") or row.get("product_name") or sku
                category = row.get("category", "General")
                cost_paise = int(round(float(row.get("cost_price", 100)) * 100))
                selling_paise = int(round(float(row.get("selling_price", 150)) * 100))
                inventory = int(row.get("inventory") or row.get("available_inventory") or 100)
                min_margin = float(row.get("min_margin") or 0.15)
                max_discount = float(row.get("max_discount") or 0.25)

                self.store.upsert_product(
                    sku=sku,
                    name=name,
                    category=category,
                    cost_price_paise=cost_paise,
                    selling_price_paise=selling_paise,
                    available_inventory=inventory,
                    min_margin_pct=min_margin,
                    max_discount_pct=max_discount,
                    is_bundle_eligible=1,
                    is_active=1,
                )
                imported += 1

        logger.info("Imported %d products from official store.csv", imported)
        return imported

    def import_policy_json_if_present(self) -> bool:
        """Import category and global policies from policy.json if placed in workspace."""
        policy_json = self.workspace_root / "policy.json"
        if not policy_json.exists():
            return False

        with open(policy_json, "r", encoding="utf-8") as f:
            data = json.load(f)

        # Ingest category policies
        for cat_item in data.get("category_policies", []):
            self.store.upsert_category_policy(
                category=cat_item["category"],
                min_margin_pct=float(cat_item.get("min_margin_pct", 0.15)),
                max_discount_pct=float(cat_item.get("max_discount_pct", 0.25)),
                bundle_discount_cap_pct=float(cat_item.get("bundle_discount_cap_pct", 0.20)),
                volume_discount_threshold=int(cat_item.get("volume_discount_threshold", 10)),
                volume_discount_pct=float(cat_item.get("volume_discount_pct", 0.05)),
            )

        logger.info("Imported official policies from policy.json")
        return True
