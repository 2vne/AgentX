"""Catalogue management and fast candidate search for Challenge 1: Anticipatory Commerce."""

from __future__ import annotations

import csv
import os
from pathlib import Path
from typing import Any, Optional


def find_data_file(rel_path: str) -> str:
    if os.path.exists(rel_path):
        return rel_path
    repo_root = Path(__file__).resolve().parents[4]
    cand = repo_root / rel_path
    if cand.exists():
        return str(cand)
    p = Path.cwd()
    for _ in range(5):
        cand = p / rel_path
        if cand.exists():
            return str(cand)
        p = p.parent
    return rel_path


class ProductCatalogue:
    """In-memory indexing and fast filtering over ~1,000 catalogue products."""

    def __init__(self, csv_path: Optional[str] = None):
        if csv_path is None:
            csv_path = "data/challenge1/catalogue.csv"

        self.csv_path = find_data_file(csv_path)
        self.products: list[dict[str, Any]] = []
        self.by_id: dict[str, dict[str, Any]] = {}
        self.load()

    def load(self) -> None:
        self.products.clear()
        self.by_id.clear()

        if not os.path.exists(self.csv_path):
            return

        with open(self.csv_path, "r", encoding="utf-8") as f:
            reader = csv.DictReader(f)
            for row in reader:
                p = {
                    "id": row["id"],
                    "name": row["name"],
                    "category": row["category"].strip().lower(),
                    "colour": row["colour"].strip().lower(),
                    "size": row["size"].strip().upper(),
                    "price": int(row["price"]),
                    "brand": row["brand"].strip(),
                    "stock": int(row.get("stock", 10)),
                }
                self.products.append(p)
                self.by_id[p["id"]] = p

    def _normalize_size(self, sz: Optional[str]) -> list[str]:
        if not sz:
            return []
        s = sz.strip().upper()
        if s in ["M", "MEDIUM"]:
            return ["M", "MEDIUM"]
        if s in ["S", "SMALL"]:
            return ["S", "SMALL"]
        if s in ["L", "LARGE"]:
            return ["L", "LARGE"]
        if s in ["XL", "EXTRA LARGE"]:
            return ["XL", "EXTRA LARGE"]
        if s in ["ONE SIZE", "STANDARD", "STD"]:
            return ["ONE SIZE", "STANDARD"]
        return [s]

    def search(
        self,
        category: Optional[str] = None,
        colour: Optional[str] = None,
        size: Optional[str] = None,
        brand: Optional[str] = None,
        max_price: Optional[int] = None,
        min_price: Optional[int] = None,
        limit: int = 10,
    ) -> list[dict[str, Any]]:
        """Filter products matching all specified non-None criteria."""
        results = []

        cat_norm = category.strip().lower() if category else None
        col_norm = colour.strip().lower() if colour else None
        valid_sizes = self._normalize_size(size)
        br_norm = brand.strip().lower() if brand else None

        for p in self.products:
            if cat_norm and p["category"] != cat_norm:
                continue
            if col_norm and p["colour"] != col_norm:
                continue
            if valid_sizes and p["size"].upper() not in valid_sizes:
                continue
            if br_norm and p["brand"].lower() != br_norm:
                continue
            if max_price is not None and p["price"] > max_price:
                continue
            if min_price is not None and p["price"] < min_price:
                continue

            results.append(p)

        results.sort(key=lambda x: x["price"])
        return results[:limit]

    def count_matches(
        self,
        category: Optional[str] = None,
        colour: Optional[str] = None,
        size: Optional[str] = None,
        brand: Optional[str] = None,
        max_price: Optional[int] = None,
        min_price: Optional[int] = None,
    ) -> int:
        """Count products matching all specified non-None criteria."""
        cat_norm = category.strip().lower() if category else None
        col_norm = colour.strip().lower() if colour else None
        valid_sizes = self._normalize_size(size)
        br_norm = brand.strip().lower() if brand else None

        cnt = 0
        for p in self.products:
            if cat_norm and p["category"] != cat_norm:
                continue
            if col_norm and p["colour"] != col_norm:
                continue
            if valid_sizes and p["size"].upper() not in valid_sizes:
                continue
            if br_norm and p["brand"].lower() != br_norm:
                continue
            if max_price is not None and p["price"] > max_price:
                continue
            if min_price is not None and p["price"] < min_price:
                continue
            cnt += 1
        return cnt


# Global singleton instance
catalogue_instance = ProductCatalogue()
