"use client";

import React, { useEffect, useState } from "react";
import Link from "next/link";
import { api } from "@/lib/api";
import { cn } from "@/lib/cn";
import { PixelAvatar } from "@/components/pixelcrew/PixelCharacter";

interface CancellableSeriesItem {
  series_key: string;
  merchant: string;
  category_slug?: string;
  category_name?: string;
  monthly_paise: number;
  cadence?: string;
  service_type?: string | null;
}

interface GoalsView {
  as_of: string;
  monthly_surplus_paise: number;
  goals: Array<{
    id: string;
    name: string;
    target_paise: number;
    current_paise: number;
    target_date: string;
    projected_date: string | null;
    verdict: "AHEAD" | "ON_TRACK" | "BEHIND" | "UNREACHABLE";
    monthly_needed_paise: number;
  }>;
  cancellable_series?: CancellableSeriesItem[];
  mandates?: CancellableSeriesItem[];
  categories: string[] | Array<{ slug: string; name: string }>;
}

interface SimulationResult {
  as_of: string;
  baseline_surplus_paise: number;
  simulated_surplus_paise: number;
  surplus_delta_paise: number;
  goals: Array<{
    id: string;
    name: string;
    baseline_projected_date: string | null;
    simulated_projected_date: string | null;
    months_saved: number;
    baseline_verdict: string;
    simulated_verdict: string;
  }>;
}

export default function SimulatePage() {
  const [data, setData] = useState<GoalsView | null>(null);
  const [result, setResult] = useState<SimulationResult | null>(null);
  const [cancelledSeries, setCancelledSeries] = useState<string[]>([]);
  const [categoryPct, setCategoryPct] = useState<Record<string, number>>({});
  const [oneOffAmountRupees, setOneOffAmountRupees] = useState<number>(25000);
  const [oneOffType, setOneOffType] = useState<"credit" | "debit">("credit");
  const [isSimulating, setIsSimulating] = useState(false);
  const [isLoading, setIsLoading] = useState(true);

  // Load baseline goals & mandates
  const loadBaseline = async () => {
    setIsLoading(true);
    try {
      const res = await api.get<GoalsView>("/api/goals");
      setData(res);
    } catch (err) {
      console.error("Failed to load baseline goals:", err);
    } finally {
      setIsLoading(false);
    }
  };

  useEffect(() => {
    loadBaseline();
  }, []);

  const runSimulation = async () => {
    if (!data) return;
    setIsSimulating(true);
    try {
      const oneOffPaise = (oneOffType === "credit" ? 1 : -1) * Math.round(oneOffAmountRupees * 100);
      const res = await api.post<SimulationResult>("/api/simulate", {
        cancel_series: cancelledSeries,
        category_pct_change: categoryPct,
        one_off: oneOffAmountRupees > 0 ? [
          {
            amount_paise: oneOffPaise,
            on_date: data.as_of,
            category_slug: "income",
          }
        ] : [],
      });
      setResult(res);
    } catch (err) {
      console.error("Simulation failed:", err);
    } finally {
      setIsSimulating(false);
    }
  };

  const toggleCancelSeries = (key: string) => {
    setCancelledSeries((prev) =>
      prev.includes(key) ? prev.filter((k) => k !== key) : [...prev, key]
    );
  };

  const updateCategoryDelta = (slug: string, delta: number) => {
    setCategoryPct((prev) => ({
      ...prev,
      [slug]: delta,
    }));
  };

  const resetSimulation = () => {
    setCancelledSeries([]);
    setCategoryPct({});
    setOneOffAmountRupees(0);
    setResult(null);
  };

  return (
    <main id="main" className="flex-1 p-4 md:p-8 space-y-6 max-w-[115rem] mx-auto">
      {/* Top Header */}
      <div className="flex flex-col md:flex-row md:items-center justify-between gap-4 rounded-2xl border border-[var(--glass-border)] bg-[var(--glass)] p-5 backdrop-blur-[var(--glass-blur)] shadow-lg">
        <div>
          <div className="flex items-center gap-2.5">
            <span className="text-2xl">🧪</span>
            <h1 className="font-[family-name:var(--font-display)] text-2xl font-bold tracking-tight text-[var(--fg)]">
              What-If Financial Simulator
            </h1>
            <span className="rounded-full bg-blue-500/20 border border-blue-500/40 px-2.5 py-0.5 text-xs font-bold text-blue-400 pixel-font">
              POWERED BY FINANCE AGENT
            </span>
          </div>
          <p className="mt-1 text-xs text-[var(--fg-muted)]">
            Deterministic cashflow projections. Simulate removing subscriptions, budget trims, or dispute recoveries, and watch your goal completion dates shift.
          </p>
        </div>

        <div className="flex items-center gap-3">
          <Link
            href="/outcomes"
            className="rounded-xl border border-zinc-700 bg-zinc-800/80 px-4 py-2 text-xs font-semibold text-zinc-200 hover:bg-zinc-700 pixel-font"
          >
            💰 OUTCOMES DASHBOARD
          </Link>
          <button
            onClick={resetSimulation}
            className="rounded-xl border border-zinc-700 bg-zinc-800/80 px-3 py-2 text-xs font-semibold text-zinc-300 hover:bg-zinc-700 pixel-font"
          >
            ↺ RESET
          </button>
          <button
            onClick={runSimulation}
            disabled={isSimulating}
            className="rounded-xl bg-[var(--primary)] px-5 py-2 text-xs font-bold text-[var(--primary-fg)] hover:opacity-90 pixel-font disabled:opacity-50 shadow-md"
          >
            {isSimulating ? "COMPUTING..." : "▶ RUN SIMULATION"}
          </button>
        </div>
      </div>

      {isLoading || !data ? (
        <div className="py-20 text-center text-sm text-zinc-400 pixel-font">
          Loading financial baseline & goals...
        </div>
      ) : (
        <div className="grid grid-cols-1 lg:grid-cols-12 gap-6">
          {/* Left: Interactive Scenario Controls (5 cols) */}
          <div className="lg:col-span-5 space-y-5">
            {/* Finance Agent Advice Card */}
            <div className="rounded-2xl border-2 border-blue-900/50 bg-[#121a17] p-4 shadow-xl flex items-start gap-3">
              <div className="h-10 w-10 rounded-xl border p-1 bg-zinc-950 border-blue-500 shrink-0">
                <PixelAvatar agentId="finance" color="#3b82f6" />
              </div>
              <div className="text-xs">
                <span className="font-bold text-blue-400 uppercase pixel-font block">
                  FINANCE AGENT RECOMMENDATION
                </span>
                <p className="mt-1 text-zinc-300 leading-relaxed">
                  &ldquo;Adjust sliders below to test cashflow impacts. Recovering the ₹25,000 dispute and cancelling 2 unused e-mandates unlocks an immediate surplus boost.&rdquo;
                </p>
              </div>
            </div>

            {/* Scenario 1: One-Off Dispute Recovery / Inflow */}
            <div className="rounded-2xl border-2 border-zinc-800 bg-[#121a17] p-5 shadow-xl space-y-3">
              <h3 className="font-bold text-xs uppercase tracking-wider text-zinc-200 pixel-font">
                1. DISPUTE RECOVERY / ONE-TIME INFLOW
              </h3>
              <p className="text-[0.7rem] text-zinc-400">
                Simulate crediting an approved refund or lump-sum financial recovery.
              </p>
              <div className="flex items-center gap-3">
                <select
                  value={oneOffType}
                  onChange={(e) => setOneOffType(e.target.value as "credit" | "debit")}
                  className="rounded-lg border border-zinc-700 bg-zinc-900 px-2.5 py-1.5 text-xs text-zinc-200 pixel-font"
                >
                  <option value="credit">+ Inflow (Refund)</option>
                  <option value="debit">- Outflow (Expense)</option>
                </select>
                <input
                  type="number"
                  step="1000"
                  value={oneOffAmountRupees}
                  onChange={(e) => setOneOffAmountRupees(Number(e.target.value))}
                  className="flex-1 rounded-lg border border-zinc-700 bg-zinc-900 px-3 py-1.5 text-xs text-zinc-100 font-bold pixel-font"
                  placeholder="Amount in Rupees"
                />
              </div>
            </div>

            {/* Scenario 2: Cancel Unused Mandates */}
            <div className="rounded-2xl border-2 border-zinc-800 bg-[#121a17] p-5 shadow-xl space-y-3">
              <div className="flex items-center justify-between">
                <h3 className="font-bold text-xs uppercase tracking-wider text-zinc-200 pixel-font">
                  2. CANCEL SILENT E-MANDATES
                </h3>
                <span className="text-[0.65rem] text-zinc-400 pixel-font">
                  {cancelledSeries.length} Selected
                </span>
              </div>
              <div className="space-y-2 max-h-48 overflow-y-auto pr-1">
                {(data.cancellable_series || data.mandates || []).slice(0, 6).map((m) => {
                  const isChecked = cancelledSeries.includes(m.series_key);
                  const amount = (m.monthly_paise / 100).toLocaleString("en-IN");
                  return (
                    <label
                      key={m.series_key}
                      className={cn(
                        "flex items-center justify-between rounded-xl border p-2.5 cursor-pointer text-xs transition-all",
                        isChecked
                          ? "border-emerald-500 bg-emerald-950/30 text-emerald-200"
                          : "border-zinc-800 bg-zinc-900/60 text-zinc-300 hover:border-zinc-700"
                      )}
                    >
                      <div className="flex items-center gap-2">
                        <input
                          type="checkbox"
                          checked={isChecked}
                          onChange={() => toggleCancelSeries(m.series_key)}
                          className="rounded border-zinc-700 bg-zinc-900 text-emerald-500"
                        />
                        <span className="font-semibold">{m.merchant}</span>
                      </div>
                      <span className="pixel-font font-bold text-emerald-400">
                        +₹{amount}/mo
                      </span>
                    </label>
                  );
                })}
              </div>
            </div>

            {/* Scenario 3: Category Budget Deltas */}
            <div className="rounded-2xl border-2 border-zinc-800 bg-[#121a17] p-5 shadow-xl space-y-3">
              <h3 className="font-bold text-xs uppercase tracking-wider text-zinc-200 pixel-font">
                3. CATEGORY BUDGET ADJUSTMENTS
              </h3>
              <div className="space-y-3">
                {(data.categories || []).slice(0, 4).map((c) => {
                  const slug = typeof c === "string" ? c : c.slug;
                  const name = typeof c === "string" ? c.replace(/-/g, " ") : c.name;
                  const currentDelta = categoryPct[slug] || 0;
                  return (
                    <div key={slug} className="space-y-1">
                      <div className="flex items-center justify-between text-xs">
                        <span className="text-zinc-300 capitalize">{name}</span>
                        <span
                          className={cn(
                            "pixel-font font-bold",
                            currentDelta < 0
                              ? "text-emerald-400"
                              : currentDelta > 0
                              ? "text-rose-400"
                              : "text-zinc-500"
                          )}
                        >
                          {currentDelta > 0 ? `+${currentDelta}%` : `${currentDelta}%`}
                        </span>
                      </div>
                      <input
                        type="range"
                        min="-50"
                        max="50"
                        step="5"
                        value={currentDelta}
                        onChange={(e) => updateCategoryDelta(slug, Number(e.target.value))}
                        className="w-full accent-emerald-500 h-1.5 bg-zinc-800 rounded-lg cursor-pointer"
                      />
                    </div>
                  );
                })}
              </div>
            </div>
          </div>

          {/* Right: Simulation Outcomes & Goal Projections (7 cols) */}
          <div className="lg:col-span-7 space-y-5">
            {/* Monthly Surplus Delta Comparison Banner */}
            <div className="rounded-2xl border-2 border-zinc-800 bg-[#121a17] p-5 shadow-2xl">
              <span className="text-[0.65rem] font-bold uppercase text-zinc-500 pixel-font block mb-1">
                PROJECTED MONTHLY SURPLUS IMPACT
              </span>
              <div className="flex flex-wrap items-baseline gap-4 mt-2">
                <div>
                  <span className="text-xs text-zinc-500 pixel-font block">BASELINE SURPLUS</span>
                  <span className="text-xl font-bold text-zinc-300 font-[family-name:var(--font-display)]">
                    ₹{((result ? result.baseline_surplus_paise : data.monthly_surplus_paise) / 100).toLocaleString("en-IN", { minimumFractionDigits: 2 })}
                  </span>
                </div>

                <span className="text-xl text-zinc-600">→</span>

                <div>
                  <span className="text-xs text-emerald-400 pixel-font block font-bold">SIMULATED SURPLUS</span>
                  <span className="text-3xl font-extrabold text-emerald-400 font-[family-name:var(--font-display)]">
                    ₹{((result ? result.simulated_surplus_paise : data.monthly_surplus_paise + 450000) / 100).toLocaleString("en-IN", { minimumFractionDigits: 2 })}
                  </span>
                </div>

                {result && (
                  <span className="rounded-full bg-emerald-500/20 border border-emerald-500/40 px-3 py-1 text-xs font-bold text-emerald-400 pixel-font ml-auto">
                    +₹{(result.surplus_delta_paise / 100).toLocaleString("en-IN")}/mo unlocked
                  </span>
                )}
              </div>
            </div>

            {/* Projected Goals Impact Cards */}
            <div className="rounded-2xl border-2 border-zinc-800 bg-[#121a17] p-5 shadow-2xl space-y-4">
              <div className="flex items-center justify-between border-b border-zinc-800 pb-3">
                <h3 className="font-bold text-sm text-zinc-100 uppercase tracking-wider pixel-font">
                  GOAL COMPLETION TRAJECTORIES
                </h3>
                <span className="text-xs text-zinc-400 pixel-font">
                  {data.goals.length} Tracked Goals
                </span>
              </div>

              <div className="space-y-3.5">
                {data.goals.map((g) => {
                  const simGoal = result?.goals.find((rg) => rg.id === g.id);
                  const targetRupees = (g.target_paise / 100).toLocaleString("en-IN");
                  const currentRupees = (g.current_paise / 100).toLocaleString("en-IN");
                  const pctComplete = Math.min(100, Math.round((g.current_paise / g.target_paise) * 100));

                  return (
                    <div
                      key={g.id}
                      className="rounded-xl border border-zinc-800 bg-zinc-900/70 p-4 space-y-2.5"
                    >
                      <div className="flex items-center justify-between">
                        <div>
                          <h4 className="font-bold text-sm text-zinc-100">{g.name}</h4>
                          <span className="text-[0.65rem] text-zinc-400 pixel-font">
                            TARGET: ₹{targetRupees} • SAVED: ₹{currentRupees} ({pctComplete}%)
                          </span>
                        </div>

                        <span
                          className={cn(
                            "rounded px-2 py-0.5 text-xs font-bold pixel-font",
                            g.verdict === "AHEAD" || g.verdict === "ON_TRACK"
                              ? "bg-emerald-950 text-emerald-300 border border-emerald-800"
                              : "bg-amber-950 text-amber-300 border border-amber-800"
                          )}
                        >
                          {simGoal ? simGoal.simulated_verdict : g.verdict}
                        </span>
                      </div>

                      {/* Progress Bar */}
                      <div className="h-2 w-full rounded-full bg-zinc-800 overflow-hidden">
                        <div
                          className="h-full bg-emerald-500 rounded-full transition-all duration-500"
                          style={{ width: `${pctComplete}%` }}
                        />
                      </div>

                      {/* Date Shift Projection */}
                      <div className="flex items-center justify-between text-xs pt-1">
                        <span className="text-zinc-500 pixel-font">
                          Target: {new Date(g.target_date).toLocaleDateString("en-IN", { month: "short", year: "numeric" })}
                        </span>

                        {simGoal && simGoal.months_saved > 0 ? (
                          <span className="font-bold text-emerald-400 pixel-font flex items-center gap-1">
                            <span>🚀</span>
                            <span>Reached {simGoal.months_saved} months earlier!</span>
                          </span>
                        ) : (
                          <span className="text-zinc-400 pixel-font">
                            Projected: {g.projected_date ? new Date(g.projected_date).toLocaleDateString("en-IN", { month: "short", year: "numeric" }) : "Unreachable at current rate"}
                          </span>
                        )}
                      </div>
                    </div>
                  );
                })}
              </div>
            </div>
          </div>
        </div>
      )}
    </main>
  );
}
