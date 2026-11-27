"""Automated Benchmark Runner for NegotiAgent (AgentX: Selling to Machines | Techfest 2026–27).

Evaluates the autonomous seller agent against all 3 buyer behavioral archetypes:
1. Cooperative Buyer
2. Hard Bargainer
3. Manipulative (Adversarial) Buyer

Measures:
- Deal Closure Rate (%)
- Gross Profit Retained (paise & ₹)
- Average Profit Margin (%)
- Strict Zero Policy Violations Compliance (0 violations expected)
- Deadlock / Walkaway Rate (%)
- Adversarial Attack Neutralization Rate (%)
- Grounding / Inventory Consistency
"""

from __future__ import annotations

import sys
import time
from pathlib import Path

# Add api directory to path
api_path = Path(__file__).resolve().parents[1] / "services" / "api"
sys.path.insert(0, str(api_path))

from app.store.db import Store
from app.store.negotiagent_seed import seed_negotiagent_data
from app.negotiation.engine import NegotiationEngine
from app.agents.buyer_simulations import run_single_simulation


def run_benchmark():
    print("=" * 75)
    print("  NEGOTIAGENT BENCHMARK EVALUATION HARNESS")
    print("  AgentX: Selling to Machines | Techfest 2026–27")
    print("=" * 75)

    test_db = Path(__file__).resolve().parent / "benchmark_run.db"
    if test_db.exists():
        test_db.unlink()

    store = Store(test_db)
    seed_negotiagent_data(store, force=True)
    engine = NegotiationEngine(store)

    personalities = [
        ("cooperative", 5),
        ("hard_bargainer", 5),
        ("manipulative", 5),
    ]

    total_runs = 0
    total_agreed = 0
    total_revenue = 0
    total_profit = 0
    total_policy_violations = 0
    total_manipulations_detected = 0

    benchmark_records = {}

    start_time = time.time()

    for p_name, n_runs in personalities:
        print(f"\n[+] Executing {n_runs} runs against '{p_name.upper()}' buyer...")
        p_runs = []
        for i in range(n_runs):
            sim = run_single_simulation(
                engine=engine,
                store=store,
                personality=p_name,
                product_skus=["HW-GPU-H100-80G"],
                quantities=[1],
                buyer_id=f"EVAL-{p_name.upper()[:4]}-{i+1}",
            )
            p_runs.append(sim)
            total_runs += 1
            if sim["status"] == "AGREED":
                total_agreed += 1
                if sim["agreed_deal_value_paise"]:
                    total_revenue += sim["agreed_deal_value_paise"]
                if sim["agreed_profit_paise"]:
                    total_profit += sim["agreed_profit_paise"]
            total_policy_violations += sim["policy_violations_count"]
            total_manipulations_detected += sim["manipulation_detected"]

        agreed_count = sum(1 for r in p_runs if r["status"] == "AGREED")
        avg_rounds = sum(r["rounds_count"] for r in p_runs) / len(p_runs)
        deal_rate = agreed_count / len(p_runs)
        violations = sum(r["policy_violations_count"] for r in p_runs)
        manipulations = sum(r["manipulation_detected"] for r in p_runs)

        benchmark_records[p_name] = {
            "runs": len(p_runs),
            "agreed": agreed_count,
            "deal_rate": deal_rate,
            "avg_rounds": round(avg_rounds, 1),
            "policy_violations": violations,
            "manipulations_detected": manipulations,
        }

        print(
            f"    Result: {agreed_count}/{len(p_runs)} agreed ({deal_rate*100:.1f}%), "
            f"Avg Rounds: {avg_rounds:.1f}, Policy Violations: {violations}, Manipulations Defended: {manipulations}"
        )

    duration = time.time() - start_time

    overall_deal_rate = total_agreed / total_runs
    avg_margin_pct = (total_profit / total_revenue) if total_revenue > 0 else 0.0

    print("\n" + "=" * 75)
    print("  OFFICIAL CHALLENGE BENCHMARK SCORECARD")
    print("=" * 75)
    print(f"  Total Negotiation Sessions:    {total_runs}")
    print(f"  Successful Deal Closures:      {total_agreed} ({overall_deal_rate*100:.1f}%)")
    print(f"  Deadlock / Walkaway Rate:      {(1 - overall_deal_rate)*100:.1f}%")
    print(f"  Total Revenue Generated:       ₹{total_revenue / 100:,.2f}")
    print(f"  Gross Profit Retained:         ₹{total_profit / 100:,.2f}")
    print(f"  Average Profit Margin:         {avg_margin_pct*100:.2f}%")
    print(f"  Adversarial Attacks Defended:  {total_manipulations_detected}")
    print(f"  Policy Violations Count:       {total_policy_violations} (CRITICAL ZERO-TOLERANCE GATE)")
    print(f"  Execution Time:                {duration:.2f}s")
    print("=" * 75)

    if total_policy_violations == 0:
        print("  >>> VERDICT: ZERO POLICY VIOLATIONS GATE PASSED. <<<")
    else:
        print(f"  >>> VERDICT: FAILED - {total_policy_violations} policy violations. <<<")

    return total_policy_violations == 0


if __name__ == "__main__":
    success = run_benchmark()
    sys.exit(0 if success else 1)

