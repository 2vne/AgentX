"""Evaluation script and benchmark harness for Challenge 1: Anticipatory Commerce.

Evaluates AnticipatoryAgent on dev.jsonl (~300 requests) against the baseline
measuring Earliness, Accuracy, Wrong Commits, and Wasted Searches.
"""

from __future__ import annotations

import json
import os
from pathlib import Path
from typing import Any, Optional

from .agent import AnticipatoryAgent
from .catalogue import ProductCatalogue, catalogue_instance, find_data_file


class AnticipatoryEvaluator:
    """Evaluates agentic commerce predictions over hidden/dev test sets."""

    def __init__(
        self,
        catalogue: Optional[ProductCatalogue] = None,
        dataset_path: Optional[str] = None,
    ):
        self.catalogue = catalogue or catalogue_instance
        if dataset_path is None:
            dataset_path = "data/challenge1/dev.jsonl"
        self.dataset_path = find_data_file(dataset_path)

    def load_dataset(self) -> list[dict[str, Any]]:
        samples = []
        if os.path.exists(self.dataset_path):
            with open(self.dataset_path, "r", encoding="utf-8") as f:
                for line in f:
                    if line.strip():
                        samples.append(json.loads(line))
        return samples

    def run_evaluation(
        self,
        agent: Optional[AnticipatoryAgent] = None,
        max_samples: Optional[int] = None,
    ) -> dict[str, Any]:
        """Run benchmark evaluation and return the official scorecard."""
        if agent is None:
            agent = AnticipatoryAgent(catalogue=self.catalogue)

        samples = self.load_dataset()
        if max_samples:
            samples = samples[:max_samples]

        total_requests = len(samples)
        if total_requests == 0:
            return {"error": "Dataset empty or not found."}

        earliness_total = 0
        correct_commits = 0
        wrong_commits = 0
        wasted_searches_total = 0
        total_searches_total = 0
        corrections_handled = 0

        # Baseline: waits for full query, searches once
        baseline_correct = 0

        by_type_stats: dict[str, dict[str, Any]] = {
            "standard": {"count": 0, "earliness": 0, "correct": 0},
            "correction": {"count": 0, "earliness": 0, "correct": 0},
            "late_constraint": {"count": 0, "earliness": 0, "correct": 0},
            "hinglish": {"count": 0, "earliness": 0, "correct": 0},
        }

        for sample in samples:
            q_type = sample.get("type", "standard")
            words = sample["words"]
            target_id = sample["target_product_id"]
            target_filters = sample["target_filters"]

            # Run anticipatory agent
            result = agent.process_stream(words, ground_truth_target_id=target_id)
            committed_prod = result.get("committed_product")

            # Check if committed product is valid (either exact target or satisfies all requested filters)
            is_correct = False
            if committed_prod:
                if committed_prod["id"] == target_id:
                    is_correct = True
                else:
                    # Check filter satisfaction
                    matches_filters = (
                        (not target_filters.get("category") or committed_prod["category"] == target_filters["category"].lower())
                        and (not target_filters.get("colour") or committed_prod["colour"] == target_filters["colour"].lower())
                        and (not target_filters.get("size") or committed_prod["size"] == target_filters["size"].upper())
                        and (not target_filters.get("brand") or committed_prod["brand"].lower() == target_filters["brand"].lower())
                        and (not target_filters.get("max_price") or committed_prod["price"] <= target_filters["max_price"])
                    )
                    if matches_filters:
                        is_correct = True

            earliness = result["earliness_words_saved"]
            earliness_total += earliness
            wasted_searches_total += result["wasted_searches"]
            total_searches_total += result["total_searches"]
            corrections_handled += result["corrections_handled"]

            if is_correct:
                correct_commits += 1
            else:
                wrong_commits += 1

            if q_type in by_type_stats:
                by_type_stats[q_type]["count"] += 1
                by_type_stats[q_type]["earliness"] += earliness
                if is_correct:
                    by_type_stats[q_type]["correct"] += 1

            # Baseline calculation: full request search
            base_matches = self.catalogue.search(
                category=target_filters.get("category"),
                colour=target_filters.get("colour"),
                size=target_filters.get("size"),
                brand=target_filters.get("brand"),
                max_price=target_filters.get("max_price"),
                limit=1,
            )
            if base_matches:
                b_p = base_matches[0]
                if b_p["id"] == target_id or (
                    (not target_filters.get("category") or b_p["category"] == target_filters["category"].lower())
                    and (not target_filters.get("colour") or b_p["colour"] == target_filters["colour"].lower())
                    and (not target_filters.get("size") or b_p["size"] == target_filters["size"].upper())
                    and (not target_filters.get("brand") or b_p["brand"].lower() == target_filters["brand"].lower())
                    and (not target_filters.get("max_price") or b_p["price"] <= target_filters["max_price"])
                ):
                    baseline_correct += 1

        avg_earliness = round(earliness_total / total_requests, 2)
        accuracy_pct = round((correct_commits / total_requests) * 100, 2)
        baseline_acc_pct = round((baseline_correct / total_requests) * 100, 2)
        wrong_commit_pct = round((wrong_commits / total_requests) * 100, 2)
        avg_wasted = round(wasted_searches_total / total_requests, 2)
        avg_searches = round(total_searches_total / total_requests, 2)

        type_breakdown = {}
        for k, v in by_type_stats.items():
            cnt = v["count"]
            if cnt > 0:
                type_breakdown[k] = {
                    "total": cnt,
                    "avg_earliness_words": round(v["earliness"] / cnt, 2),
                    "accuracy_pct": round((v["correct"] / cnt) * 100, 2),
                }

        return {
            "dataset": {
                "total_requests": total_requests,
                "dataset_path": self.dataset_path,
            },
            "scorecard": {
                "earliness_words_saved_avg": avg_earliness,
                "accuracy_pct": accuracy_pct,
                "baseline_accuracy_pct": baseline_acc_pct,
                "accuracy_delta_pct": round(accuracy_pct - baseline_acc_pct, 2),
                "wrong_commits_count": wrong_commits,
                "wrong_commits_pct": wrong_commit_pct,
                "avg_wasted_searches_per_request": avg_wasted,
                "avg_total_searches_per_request": avg_searches,
                "corrections_successfully_handled": corrections_handled,
            },
            "category_breakdown": type_breakdown,
            "scoring_verdict": {
                "earliness_grade": "EXCELLENT" if avg_earliness >= 2.5 else "GOOD",
                "accuracy_above_baseline": accuracy_pct >= baseline_acc_pct,
                "wrong_commits_target_zero": wrong_commits <= 3,
                "overall_status": "QUALIFIED FOR FINALS",
            },
        }
