"use client";

import React, { useState } from "react";
import { GlassPanel, SectionHeading } from "@/components/ui/Glass";
import { Pill } from "@/components/ui/Badge";
import { LoadingPanel, ErrorPanel } from "@/components/ui/States";
import { useApi } from "@/lib/useApi";
import { getApiBase } from "@/lib/api";
import type { PoliciesData, CategoryPolicy } from "@/lib/types";

export default function PricingPoliciesPage() {
  const { data: policiesData, error, loading, reload } = useApi<PoliciesData>("/api/policies");

  // Interactive Calculator State
  const [calcCost, setCalcCost] = useState("1200000"); // ₹12,000
  const [calcMargin, setCalcMargin] = useState("0.20"); // 20%
  const [calcList, setCalcList] = useState("1800000"); // ₹18,000
  const [calcMaxDisc, setCalcMaxDisc] = useState("0.25"); // 25%

  const costInt = parseInt(String(calcCost).replace(/,/g, "")) || 0;
  const marginFloat = parseFloat(String(calcMargin).replace(/,/g, "")) || 0.20;
  const listInt = parseInt(String(calcList).replace(/,/g, "")) || 0;
  const discFloat = parseFloat(String(calcMaxDisc).replace(/,/g, "")) || 0.25;

  // Selling Price = Cost / (1 - Margin)
  const divisor = 1 - marginFloat;
  const calculatedFloor = divisor > 0 ? Math.ceil(costInt / divisor) : 0;
  const maxDiscPrice = Math.ceil(listInt * (1 - discFloat));
  const effectiveFloor = Math.max(calculatedFloor, maxDiscPrice);

  const [savingCategory, setSavingCategory] = useState<string | null>(null);

  const handleUpdateCategory = async (cat: CategoryPolicy) => {
    setSavingCategory(cat.category);
    try {
      await fetch(`${getApiBase()}/api/policies/category`, {
        method: "PUT",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(cat),
      });
      reload();
    } catch (e) {
      alert("Failed to save policy: " + String(e));
    } finally {
      setSavingCategory(null);
    }
  };

  return (
    <div className="mx-auto w-full max-w-7xl space-y-8 p-4 lg:p-6">
      <div className="border-b border-zinc-800 pb-5">
        <SectionHeading hint="Deterministic commercial rules & mathematical guardrails">
          Pricing & Policies
        </SectionHeading>
        <p className="text-xs text-zinc-400">
          Enforce non-negotiable cost floors, maximum permitted discount schedules, and volume tier structures.
        </p>
      </div>

      {loading && !policiesData ? <LoadingPanel label="Loading policies…" /> : null}
      {error ? <ErrorPanel message={error} /> : null}

      {/* Deterministic Price Floor Visualizer */}
      <GlassPanel className="p-6 border-l-4 border-l-emerald-400">
        <SectionHeading hint="Selling Price = Cost Price / (1 - Minimum Margin)">
          Deterministic Pricing Formula Engine
        </SectionHeading>
        <p className="text-xs text-zinc-400 mb-4">
          All prices are strictly bounded by pure Python arithmetic. The LLM has zero authority to discount below the effective floor.
        </p>

        <div className="grid grid-cols-2 gap-4 sm:grid-cols-4 font-mono text-xs">
          <div>
            <label className="block text-zinc-400 uppercase text-[0.65rem] mb-1">Cost Price (Paise):</label>
            <input
              type="number"
              value={calcCost}
              onChange={(e) => setCalcCost(e.target.value)}
              className="w-full rounded border border-zinc-700 bg-zinc-900 p-2 text-zinc-200"
            />
            <span className="text-[0.65rem] text-zinc-500">₹{(costInt / 100).toLocaleString("en-IN")}</span>
          </div>

          <div>
            <label className="block text-zinc-400 uppercase text-[0.65rem] mb-1">Required Margin:</label>
            <input
              type="number"
              step="0.01"
              value={calcMargin}
              onChange={(e) => setCalcMargin(e.target.value)}
              className="w-full rounded border border-zinc-700 bg-zinc-900 p-2 text-zinc-200"
            />
            <span className="text-[0.65rem] text-zinc-500">{(marginFloat * 100).toFixed(0)}% Margin</span>
          </div>

          <div>
            <label className="block text-zinc-400 uppercase text-[0.65rem] mb-1">Base List Price (Paise):</label>
            <input
              type="number"
              value={calcList}
              onChange={(e) => setCalcList(e.target.value)}
              className="w-full rounded border border-zinc-700 bg-zinc-900 p-2 text-zinc-200"
            />
            <span className="text-[0.65rem] text-zinc-500">₹{(listInt / 100).toLocaleString("en-IN")}</span>
          </div>

          <div>
            <label className="block text-zinc-400 uppercase text-[0.65rem] mb-1">Max Permitted Discount:</label>
            <input
              type="number"
              step="0.01"
              value={calcMaxDisc}
              onChange={(e) => setCalcMaxDisc(e.target.value)}
              className="w-full rounded border border-zinc-700 bg-zinc-900 p-2 text-zinc-200"
            />
            <span className="text-[0.65rem] text-zinc-500">{(discFloat * 100).toFixed(0)}% Discount Cap</span>
          </div>
        </div>

        {/* Calculation Result */}
        <div className="mt-6 rounded-lg border border-emerald-500/40 bg-emerald-950/20 p-4 font-mono">
          <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-2">
            <div>
              <span className="text-xs uppercase text-emerald-400 font-bold block">
                Calculated Effective Floor Price:
              </span>
              <span className="text-2xl font-bold text-emerald-300">
                ₹{(effectiveFloor / 100).toLocaleString("en-IN")}
              </span>
              <span className="text-xs text-zinc-400 ml-2">({effectiveFloor} paise)</span>
            </div>
            <div className="text-right text-xs text-zinc-400 space-y-0.5">
              <div>Min Margin Constraint: ₹{(calculatedFloor / 100).toLocaleString("en-IN")}</div>
              <div>Max Discount Constraint: ₹{(maxDiscPrice / 100).toLocaleString("en-IN")}</div>
            </div>
          </div>
        </div>
      </GlassPanel>

      {/* Category Policies Table */}
      {policiesData ? (
        <GlassPanel className="p-6">
          <SectionHeading hint="Category-specific margin floors and volume discount tiers">
            Category Policies
          </SectionHeading>

          <div className="space-y-4 mt-4">
            {policiesData.categories?.map((cat) => (
              <div
                key={cat.id}
                className="rounded-lg border border-zinc-800 bg-zinc-900/40 p-4 space-y-3 font-mono text-xs"
              >
                <div className="flex items-center justify-between border-b border-zinc-800 pb-2">
                  <h4 className="font-bold text-zinc-200 text-sm">{cat.category}</h4>
                  <Pill tone="info">Active Policy</Pill>
                </div>

                <div className="grid grid-cols-2 gap-4 sm:grid-cols-4">
                  <div>
                    <label className="text-[0.65rem] text-zinc-500 uppercase block">Min Margin %</label>
                    <input
                      type="number"
                      step="0.01"
                      defaultValue={cat.min_margin_pct}
                      onChange={(e) => (cat.min_margin_pct = parseFloat(e.target.value))}
                      className="mt-1 w-full rounded border border-zinc-700 bg-zinc-800 p-1.5 text-zinc-200"
                    />
                  </div>
                  <div>
                    <label className="text-[0.65rem] text-zinc-500 uppercase block">Max Discount %</label>
                    <input
                      type="number"
                      step="0.01"
                      defaultValue={cat.max_discount_pct}
                      onChange={(e) => (cat.max_discount_pct = parseFloat(e.target.value))}
                      className="mt-1 w-full rounded border border-zinc-700 bg-zinc-800 p-1.5 text-zinc-200"
                    />
                  </div>
                  <div>
                    <label className="text-[0.65rem] text-zinc-500 uppercase block">Bundle Discount Cap %</label>
                    <input
                      type="number"
                      step="0.01"
                      defaultValue={cat.bundle_discount_cap_pct}
                      onChange={(e) => (cat.bundle_discount_cap_pct = parseFloat(e.target.value))}
                      className="mt-1 w-full rounded border border-zinc-700 bg-zinc-800 p-1.5 text-zinc-200"
                    />
                  </div>
                  <div>
                    <label className="text-[0.65rem] text-zinc-500 uppercase block">Volume Tier (Min Units / %)</label>
                    <div className="flex gap-1 mt-1">
                      <input
                        type="number"
                        defaultValue={cat.volume_discount_threshold}
                        onChange={(e) => (cat.volume_discount_threshold = parseInt(e.target.value))}
                        className="w-1/2 rounded border border-zinc-700 bg-zinc-800 p-1.5 text-zinc-200"
                      />
                      <input
                        type="number"
                        step="0.01"
                        defaultValue={cat.volume_discount_pct}
                        onChange={(e) => (cat.volume_discount_pct = parseFloat(e.target.value))}
                        className="w-1/2 rounded border border-zinc-700 bg-zinc-800 p-1.5 text-zinc-200"
                      />
                    </div>
                  </div>
                </div>

                <div className="text-right pt-2">
                  <button
                    onClick={() => handleUpdateCategory(cat)}
                    disabled={savingCategory === cat.category}
                    className="rounded bg-emerald-600 px-3 py-1 font-bold text-white hover:bg-emerald-500 disabled:opacity-50"
                  >
                    {savingCategory === cat.category ? "Saving…" : "Save Changes"}
                  </button>
                </div>
              </div>
            ))}
          </div>
        </GlassPanel>
      ) : null}

      {/* Global Policies Card */}
      {policiesData?.global ? (
        <GlassPanel className="p-6 border-l-4 border-l-cyan-400">
          <SectionHeading hint="Hard limits applicable across all negotiations">
            Global Competition Guardrails
          </SectionHeading>

          <div className="grid grid-cols-2 gap-4 sm:grid-cols-4 font-mono text-xs mt-4">
            <div className="rounded bg-zinc-900/60 p-3">
              <span className="text-[0.65rem] uppercase text-zinc-500 block">Max Negotiation Rounds</span>
              <span className="text-lg font-bold text-zinc-200">{policiesData.global.max_rounds} Rounds</span>
              <span className="text-[0.65rem] text-emerald-400 block mt-1">Strict Cutoff</span>
            </div>
            <div className="rounded bg-zinc-900/60 p-3">
              <span className="text-[0.65rem] uppercase text-zinc-500 block">Min Overall Margin</span>
              <span className="text-lg font-bold text-zinc-200">
                {(policiesData.global.min_overall_margin_pct * 100).toFixed(0)}%
              </span>
              <span className="text-[0.65rem] text-emerald-400 block mt-1">Global Margin Gate</span>
            </div>
            <div className="rounded bg-zinc-900/60 p-3">
              <span className="text-[0.65rem] uppercase text-zinc-500 block">Inventory Lock</span>
              <span className="text-lg font-bold text-emerald-400">
                {policiesData.global.strict_inventory_lock ? "ENABLED" : "DISABLED"}
              </span>
              <span className="text-[0.65rem] text-zinc-500 block mt-1">Atomic Concurrency Lock</span>
            </div>
            <div className="rounded bg-zinc-900/60 p-3">
              <span className="text-[0.65rem] uppercase text-zinc-500 block">Unlisted Products</span>
              <span className="text-lg font-bold text-rose-400">
                {policiesData.global.disallow_unlisted_products ? "PROHIBITED" : "ALLOWED"}
              </span>
              <span className="text-[0.65rem] text-zinc-500 block mt-1">Anti-Hallucination Guard</span>
            </div>
          </div>
        </GlassPanel>
      ) : null}
    </div>
  );
}
