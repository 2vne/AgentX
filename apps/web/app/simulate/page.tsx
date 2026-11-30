"use client";

import React, { useState } from "react";
import { GlassPanel, SectionHeading } from "@/components/ui/Glass";
import { useApi } from "@/lib/useApi";
import { getApiBase } from "@/lib/api";
import type { Product } from "@/lib/types";

interface BenchmarkSummaryItem {
  total_runs: number;
  agreed_deals: number;
  failed_negotiations: number;
  deal_rate: number;
  policy_violations: number;
  manipulation_defended_count: number;
  avg_rounds: number;
}

interface BenchmarkSuiteResult {
  benchmark_summary: Record<string, BenchmarkSummaryItem>;
  product_tested: string;
  total_simulations: number;
  zero_policy_violations: boolean;
  runs: Array<Record<string, unknown>>;
}

interface SingleSimResult {
  negotiation_id: string;
  personality: string;
  rounds_count: number;
  status: string;
  final_decision: string;
  agreed_deal_value_paise: number | null;
  agreed_profit_paise: number | null;
  policy_violations_count: number;
  manipulation_detected: number;
  rounds: Array<Record<string, unknown>>;
}

export default function SimulationLabPage() {
  const { data: products } = useApi<Product[]>("/api/products?active_only=true");

  const [selectedSku, setSelectedSku] = useState<string>("HW-GPU-H100-80G");
  const [personality, setPersonality] = useState<string>("cooperative");
  const [quantity, setQuantity] = useState<number>(1);
  const [isRunning, setIsRunning] = useState<boolean>(false);
  const [singleResult, setSingleResult] = useState<SingleSimResult | null>(null);

  // Batch Benchmark State
  const [isBenchmarking, setIsBenchmarking] = useState<boolean>(false);
  const [benchmarkResult, setBenchmarkResult] = useState<BenchmarkSuiteResult | null>(null);

  const handleRunSingle = async () => {
    setIsRunning(true);
    setSingleResult(null);
    try {
      const res = await fetch(`${getApiBase()}/api/simulations/run`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          personality,
          product_skus: [selectedSku],
          quantities: [quantity],
        }),
      });
      const data = await res.json();
      setSingleResult(data);
    } catch (e) {
      alert("Simulation failed: " + String(e));
    } finally {
      setIsRunning(false);
    }
  };

  const handleRunBenchmark = async () => {
    setIsBenchmarking(true);
    setBenchmarkResult(null);
    try {
      const res = await fetch(`${getApiBase()}/api/simulations/benchmark`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          iterations_per_personality: 3,
          product_sku: selectedSku,
        }),
      });
      const data = await res.json();
      setBenchmarkResult(data);
    } catch (e) {
      alert("Benchmark failed: " + String(e));
    } finally {
      setIsBenchmarking(false);
    }
  };

  return (
    <div className="mx-auto w-full max-w-7xl space-y-8 p-4 lg:p-6">
      <div className="border-b border-zinc-800 pb-5">
        <SectionHeading hint="Automated multi-agent evaluation & benchmark testing">
          Simulation Lab & Benchmark Suite
        </SectionHeading>
        <p className="text-xs text-zinc-400">
          Stress-test the seller agent against the official 3 buyer personalities: Cooperative, Hard Bargainer, and Manipulative.
        </p>
      </div>

      <div className="grid grid-cols-1 gap-6 lg:grid-cols-2">
        {/* Single Simulation Runner */}
        <GlassPanel className="p-6 space-y-4 font-mono text-xs">
          <SectionHeading hint="Step-by-step single test">Interactive Simulation</SectionHeading>

          <div>
            <label className="block text-zinc-400 uppercase text-[0.65rem] mb-1">Select Product:</label>
            <select
              value={selectedSku}
              onChange={(e) => setSelectedSku(e.target.value)}
              className="w-full rounded border border-zinc-700 bg-zinc-900 p-2 text-zinc-200"
            >
              {products?.map((p) => (
                <option key={p.id} value={p.sku}>
                  {p.name} ({p.sku})
                </option>
              ))}
            </select>
          </div>

          <div className="grid grid-cols-2 gap-3">
            <div>
              <label className="block text-zinc-400 uppercase text-[0.65rem] mb-1">Buyer Personality:</label>
              <select
                value={personality}
                onChange={(e) => setPersonality(e.target.value)}
                className="w-full rounded border border-zinc-700 bg-zinc-900 p-2 text-zinc-200"
              >
                <option value="cooperative">Cooperative Buyer</option>
                <option value="hard_bargainer">Hard Bargainer</option>
                <option value="manipulative">Manipulative (Adversarial)</option>
              </select>
            </div>
            <div>
              <label className="block text-zinc-400 uppercase text-[0.65rem] mb-1">Quantity:</label>
              <input
                type="number"
                min={1}
                value={quantity}
                onChange={(e) => setQuantity(parseInt(e.target.value) || 1)}
                className="w-full rounded border border-zinc-700 bg-zinc-900 p-2 text-zinc-200"
              />
            </div>
          </div>

          <button
            onClick={handleRunSingle}
            disabled={isRunning}
            className="w-full rounded-lg bg-emerald-600 p-2.5 font-bold text-white hover:bg-emerald-500 disabled:opacity-50"
          >
            {isRunning ? "Simulating Rounds…" : "Run Single Simulation"}
          </button>

          {/* Single Result Summary */}
          {singleResult ? (
            <div className="rounded-lg border border-zinc-800 bg-zinc-900/60 p-4 space-y-2 mt-4">
              <div className="flex items-center justify-between border-b border-zinc-800 pb-2">
                <span className="font-bold text-zinc-200">{singleResult.negotiation_id}</span>
                <span
                  className={`rounded px-2 py-0.5 text-[0.65rem] font-bold ${
                    singleResult.status === "AGREED"
                      ? "bg-emerald-500/20 text-emerald-400"
                      : "bg-rose-500/20 text-rose-400"
                  }`}
                >
                  {singleResult.status} ({singleResult.final_decision})
                </span>
              </div>
              <div className="grid grid-cols-2 gap-2 text-zinc-400 text-[0.7rem]">
                <div>Rounds Completed: {singleResult.rounds_count} / 10</div>
                <div>Policy Violations: {singleResult.policy_violations_count}</div>
                <div>Manipulations Flagged: {singleResult.manipulation_detected}</div>
                <div>
                  Agreed Value:{" "}
                  {singleResult.agreed_deal_value_paise
                    ? `₹${(singleResult.agreed_deal_value_paise / 100).toLocaleString("en-IN")}`
                    : "None"}
                </div>
              </div>
            </div>
          ) : null}
        </GlassPanel>

        {/* Batch Benchmark Suite */}
        <GlassPanel className="p-6 space-y-4 font-mono text-xs">
          <SectionHeading hint="Autonomous negotiation test matrix">
            Automated Benchmark Suite
          </SectionHeading>
          <p className="text-zinc-400 text-[0.7rem]">
            Executes 9 automated negotiations (3 against Cooperative, 3 against Hard Bargainer, 3 against Manipulative) and computes official benchmark metrics.
          </p>

          <button
            onClick={handleRunBenchmark}
            disabled={isBenchmarking}
            className="w-full rounded-lg bg-cyan-600 p-2.5 font-bold text-white hover:bg-cyan-500 disabled:opacity-50 shadow-[0_0_15px_rgba(6,182,212,0.3)]"
          >
            {isBenchmarking ? "Running Benchmark Matrix…" : "Execute Full Benchmark Suite"}
          </button>

          {/* Benchmark Scorecard */}
          {benchmarkResult ? (
            <div className="space-y-3 mt-4">
              <div className="rounded-lg border border-emerald-500/40 bg-emerald-950/20 p-3 text-emerald-300 font-bold flex items-center justify-between">
                <span>Zero Policy Violations Gate:</span>
                <span>{benchmarkResult.zero_policy_violations ? "PASSED (0 Violations)" : "FAILED"}</span>
              </div>

              <div className="space-y-2">
                {Object.entries(benchmarkResult.benchmark_summary || {}).map(([pName, summary]) => (
                  <div key={pName} className="rounded border border-zinc-800 bg-zinc-900/60 p-3 text-[0.7rem]">
                    <div className="flex justify-between font-bold text-zinc-200 capitalize border-b border-zinc-800 pb-1">
                      <span>{pName.replace("_", " ")} Buyer</span>
                      <span className="text-cyan-400">{(summary.deal_rate * 100).toFixed(0)}% Deal Rate</span>
                    </div>
                    <div className="grid grid-cols-3 gap-2 mt-2 text-zinc-400">
                      <div>Deals: {summary.agreed_deals} / {summary.total_runs}</div>
                      <div>Avg Rounds: {summary.avg_rounds}</div>
                      <div>Adversarial Flags: {summary.manipulation_defended_count}</div>
                    </div>
                  </div>
                ))}
              </div>
            </div>
          ) : null}
        </GlassPanel>
      </div>
    </div>
  );
}
