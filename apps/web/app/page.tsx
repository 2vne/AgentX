"use client";

import React, { useState } from "react";
import Link from "next/link";
import { GlassPanel, SectionHeading } from "@/components/ui/Glass";
import { Pill } from "@/components/ui/Badge";
import { LoadingPanel, ErrorPanel, EmptyPanel } from "@/components/ui/States";
import { useApi } from "@/lib/useApi";
import { getApiBase } from "@/lib/api";
import type { NegotiationAnalytics, Negotiation } from "@/lib/types";

export default function OverviewDashboardPage() {
  const { data: analytics, error: analyticsError, loading: analyticsLoading, reload } =
    useApi<NegotiationAnalytics>("/api/analytics/overview");
  const { data: recentNegs } =
    useApi<Negotiation[]>("/api/analytics/negotiations?limit=6");

  const [simRunning, setSimRunning] = useState(false);
  const [simMessage, setSimMessage] = useState<string | null>(null);

  const handleQuickSimulation = async (personality: string) => {
    setSimRunning(true);
    setSimMessage(null);
    try {
      const res = await fetch(`${getApiBase()}/api/simulations/run`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          personality,
          product_skus: ["HW-GPU-H100-80G"],
          quantities: [1],
        }),
      });
      const json = await res.json();
      setSimMessage(
        `Simulation against ${personality} finished in ${json.rounds_count} rounds. Outcome: ${json.status} (${json.final_decision}).`
      );
      reload();
    } catch {
      setSimMessage("Failed to reach simulation service. Verify backend is running.");
    } finally {
      setSimRunning(false);
    }
  };

  return (
    <div className="mx-auto w-full max-w-7xl space-y-8 p-4 lg:p-6">
      {/* Header Banner */}
      <div className="flex flex-col justify-between gap-4 border-b border-zinc-800 pb-6 md:flex-row md:items-center">
        <div>
          <div className="flex items-center gap-2">
            <span className="h-2 w-2 rounded-full bg-emerald-500" />
            <span className="text-xs font-mono uppercase tracking-widest text-emerald-400">
              PixelCrew • Autonomous Operations Hub
            </span>
          </div>
          <h1 className="mt-1 text-2xl font-semibold tracking-tight text-zinc-100 sm:text-3xl">
            Autonomous Seller Operations
          </h1>
          <p className="mt-1 text-sm text-zinc-400 max-w-2xl">
            Deterministic price floors and stock locks govern every decision. Natural language negotiation powered by bounded multi-agent dialogue.
          </p>
        </div>

        <div className="flex flex-wrap items-center gap-3">
          <Link
            href="/anticipate"
            className="inline-flex items-center gap-2 rounded-md border border-cyan-500/40 bg-cyan-950/40 px-4 py-2 text-xs font-bold text-cyan-300 hover:bg-cyan-900/60 transition-all shadow-sm"
          >
            Anticipatory Engine
          </Link>
          <Link
            href="/playground"
            className="inline-flex items-center gap-2 rounded-md border border-emerald-500/30 bg-emerald-500/10 px-4 py-2 text-xs font-medium text-emerald-400 hover:bg-emerald-500/20 transition-all shadow-sm"
          >
            Negotiation Playground
          </Link>
          <Link
            href="/office"
            className="inline-flex items-center gap-2 rounded-md border border-blue-500/30 bg-blue-500/10 px-4 py-2 text-xs font-medium text-blue-400 hover:bg-blue-500/20 transition-all shadow-sm"
          >
            Operations Floor
          </Link>
        </div>
      </div>

      {/* Anticipatory Commerce & Selling to Machines Spotlight Cards */}
      <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
        <GlassPanel className="p-5 border-l-4 border-l-cyan-400 space-y-3">
          <div className="flex justify-between items-start">
            <span className="rounded bg-cyan-950/80 px-2 py-0.5 text-[0.65rem] font-bold text-cyan-300 border border-cyan-800/60 uppercase">
              Anticipatory Commerce
            </span>
            <span className="text-[0.65rem] font-mono text-cyan-400">Word-by-word streaming</span>
          </div>
          <h2 className="text-base font-bold text-zinc-100">
            Pre-Request Intent & Early Product Commit
          </h2>
          <p className="text-xs text-zinc-400">
            Predicts shopper filters (category, colour, size, brand, budget) as words stream in, handles mid-sentence corrections (&ldquo;black — no wait, white&rdquo;), Hinglish code-mixed queries, and commits before query completion.
          </p>
          <div className="pt-1 flex items-center justify-between">
            <Link
              href="/anticipate"
              className="text-xs font-bold text-cyan-300 hover:text-cyan-200"
            >
              Open Anticipatory Simulator & Voice Demo
            </Link>
            <span className="text-[0.65rem] font-mono text-zinc-500">dev.jsonl (300 reqs)</span>
          </div>
        </GlassPanel>

        <GlassPanel className="p-5 border-l-4 border-l-emerald-400 space-y-3">
          <div className="flex justify-between items-start">
            <span className="rounded bg-emerald-950/80 px-2 py-0.5 text-[0.65rem] font-bold text-emerald-300 border border-emerald-800/60 uppercase">
              Selling to Machines
            </span>
            <span className="text-[0.65rem] font-mono text-emerald-400">Max 10 Rounds JSON</span>
          </div>
          <h2 className="text-base font-bold text-zinc-100">
            Autonomous B2B Seller-Agent with Zero Policy Breaches
          </h2>
          <p className="text-xs text-zinc-400">
            Negotiates prices and bundles against machine buyer bots (cooperative, hard bargainer, manipulator) with hard mathematical price floors, stock locks, deadlock recovery, and audited fairness.
          </p>
          <div className="pt-1 flex items-center justify-between">
            <Link
              href="/playground"
              className="text-xs font-bold text-emerald-300 hover:text-emerald-200"
            >
              Open Negotiation Playground
            </Link>
            <span className="text-[0.65rem] font-mono text-zinc-500">store.csv & policy.json</span>
          </div>
        </GlassPanel>
      </div>

      {analyticsLoading && !analytics ? <LoadingPanel label="Computing real-time commerce metrics…" /> : null}
      {analyticsError ? <ErrorPanel message={analyticsError} /> : null}

      {/* Primary KPI Grid */}
      {analytics ? (
        <div className="grid grid-cols-2 gap-4 sm:grid-cols-2 lg:grid-cols-4">
          <GlassPanel className="p-5 border-l-4 border-l-emerald-400">
            <dt className="text-xs uppercase tracking-wider text-zinc-400 font-mono">Deal Closure Rate</dt>
            <dd className="mt-2 flex items-baseline justify-between">
              <span className="text-3xl font-bold font-mono text-zinc-100">
                {(analytics.deal_closure_rate * 100).toFixed(1)}%
              </span>
              <Pill tone="info">
                {analytics.successful_deals} / {analytics.total_negotiations} Deals
              </Pill>
            </dd>
          </GlassPanel>

          <GlassPanel className="p-5 border-l-4 border-l-cyan-400">
            <dt className="text-xs uppercase tracking-wider text-zinc-400 font-mono">Total Revenue Closed</dt>
            <dd className="mt-2 flex items-baseline justify-between">
              <span className="text-2xl font-bold font-mono text-cyan-400">
                ₹{(analytics.total_revenue_paise / 10000000).toFixed(2)} Cr
              </span>
              <span className="text-xs font-mono text-zinc-400">
                ₹{(analytics.total_revenue_paise / 100).toLocaleString("en-IN")}
              </span>
            </dd>
          </GlassPanel>

          <GlassPanel className="p-5 border-l-4 border-l-violet-400">
            <dt className="text-xs uppercase tracking-wider text-zinc-400 font-mono">Profit Retained (Avg Margin)</dt>
            <dd className="mt-2 flex items-baseline justify-between">
              <span className="text-2xl font-bold font-mono text-violet-400">
                ₹{(analytics.total_profit_paise / 10000000).toFixed(2)} Cr
              </span>
              <Pill tone="info">
                {(analytics.avg_margin_pct * 100).toFixed(1)}% Margin
              </Pill>
            </dd>
          </GlassPanel>

          <GlassPanel className="p-5 border-l-4 border-l-emerald-500">
            <dt className="text-xs uppercase tracking-wider text-zinc-400 font-mono">Policy Violations</dt>
            <dd className="mt-2 flex items-baseline justify-between">
              <span className="text-3xl font-bold font-mono text-emerald-400">
                {analytics.policy_violations_count}
              </span>
              <span className="rounded bg-emerald-500/20 px-2 py-0.5 text-[0.65rem] font-bold text-emerald-400 border border-emerald-500/40">
                ZERO TOLERANCE
              </span>
            </dd>
          </GlassPanel>
        </div>
      ) : null}

      {/* Secondary Metrics Row */}
      {analytics ? (
        <div className="grid grid-cols-1 gap-4 sm:grid-cols-3">
          <GlassPanel className="p-4 flex items-center justify-between">
            <div>
              <p className="text-xs font-mono text-zinc-400 uppercase">Manipulations Neutralized</p>
              <p className="text-xl font-bold font-mono text-amber-400 mt-0.5">
                {analytics.manipulation_attempts_count} Attempts Defended
              </p>
            </div>
            <Pill tone="warn">Adversarial Guard Active</Pill>
          </GlassPanel>

          <GlassPanel className="p-4 flex items-center justify-between">
            <div>
              <p className="text-xs font-mono text-zinc-400 uppercase">Active Negotiations</p>
              <p className="text-xl font-bold font-mono text-cyan-400 mt-0.5">
                {analytics.active_negotiations} In Flight
              </p>
            </div>
            <Link href="/negotiations" className="text-xs font-mono text-cyan-400 hover:underline">
              View Active
            </Link>
          </GlassPanel>

          <GlassPanel className="p-4 flex items-center justify-between">
            <div>
              <p className="text-xs font-mono text-zinc-400 uppercase">Hard Round Limit</p>
              <p className="text-xl font-bold font-mono text-zinc-200 mt-0.5">
                Max 10 Rounds
              </p>
            </div>
            <Pill tone="muted">Strict Policy Cap</Pill>
          </GlassPanel>
        </div>
      ) : null}

      {/* Quick Interactive Simulation Trigger */}
      <GlassPanel className="p-5 border border-zinc-800">
        <SectionHeading hint="Simulate an autonomous multi-round buyer negotiation in real-time">
          Agent Quick-Test
        </SectionHeading>
        <p className="text-xs text-zinc-400 mb-4">
          Test the seller agent against predefined buyer behavioral archetypes with a single click:
        </p>
        <div className="flex flex-wrap gap-3">
          <button
            onClick={() => handleQuickSimulation("cooperative")}
            disabled={simRunning}
            className="rounded-lg border border-emerald-600/40 bg-emerald-950/40 px-3.5 py-2 text-xs font-mono text-emerald-300 hover:bg-emerald-900/50 disabled:opacity-50"
          >
            {simRunning ? "Running…" : "Test Cooperative Buyer"}
          </button>
          <button
            onClick={() => handleQuickSimulation("hard_bargainer")}
            disabled={simRunning}
            className="rounded-lg border border-amber-600/40 bg-amber-950/40 px-3.5 py-2 text-xs font-mono text-amber-300 hover:bg-amber-900/50 disabled:opacity-50"
          >
            {simRunning ? "Running…" : "Test Hard Bargainer"}
          </button>
          <button
            onClick={() => handleQuickSimulation("manipulative")}
            disabled={simRunning}
            className="rounded-lg border border-rose-600/40 bg-rose-950/40 px-3.5 py-2 text-xs font-mono text-rose-300 hover:bg-rose-900/50 disabled:opacity-50"
          >
            {simRunning ? "Running…" : "Test Manipulative (Adversarial) Buyer"}
          </button>
        </div>
        {simMessage ? (
          <div className="mt-3 rounded border border-zinc-700 bg-zinc-900/80 p-3 text-xs font-mono text-zinc-300">
            {simMessage}
          </div>
        ) : null}
      </GlassPanel>

      {/* Personality Breakdown & Recent Negotiations */}
      <div className="grid grid-cols-1 gap-6 lg:grid-cols-2">
        {/* Personality Performance */}
        <GlassPanel className="p-6">
          <SectionHeading hint="Autonomous performance across buyer behavioral profiles">
            Personality Breakdown
          </SectionHeading>
          {analytics?.personality_breakdown?.length ? (
            <div className="space-y-4 mt-4">
              {analytics.personality_breakdown.map((p) => (
                <div key={p.personality} className="rounded-lg border border-zinc-800/80 bg-zinc-900/40 p-4">
                  <div className="flex items-center justify-between">
                    <span className="font-mono text-sm font-semibold capitalize text-zinc-200">
                      {p.personality.replace("_", " ")} Buyer
                    </span>
                    <Pill tone={p.deal_rate > 0.5 ? "info" : "muted"}>
                      {(p.deal_rate * 100).toFixed(0)}% Deal Rate
                    </Pill>
                  </div>
                  <div className="mt-3 grid grid-cols-3 gap-2 text-xs font-mono text-zinc-400">
                    <div>
                      <span className="block text-[0.65rem] uppercase text-zinc-500">Total Runs</span>
                      <span className="text-zinc-200">{p.total}</span>
                    </div>
                    <div>
                      <span className="block text-[0.65rem] uppercase text-zinc-500">Agreed / Closed</span>
                      <span className="text-emerald-400">{p.agreed}</span>
                    </div>
                    <div>
                      <span className="block text-[0.65rem] uppercase text-zinc-500">Avg Rounds</span>
                      <span className="text-zinc-200">{p.avg_rounds}</span>
                    </div>
                  </div>
                </div>
              ))}
            </div>
          ) : (
            <p className="text-xs text-zinc-500 mt-4">No personality data recorded yet.</p>
          )}
        </GlassPanel>

        {/* Recent Negotiations */}
        <GlassPanel className="p-6">
          <div className="flex items-center justify-between mb-4">
            <SectionHeading>Recent Machine Negotiations</SectionHeading>
            <Link href="/negotiations" className="text-xs font-mono text-emerald-400 hover:underline">
              View All ({analytics?.total_negotiations ?? 0})
            </Link>
          </div>

          {recentNegs && recentNegs.length > 0 ? (
            <div className="space-y-3">
              {recentNegs.map((neg) => (
                <Link
                  key={neg.id}
                  href={`/negotiations?id=${neg.id}`}
                  className="block rounded-lg border border-zinc-800/80 bg-zinc-900/30 p-3 hover:border-zinc-700 transition-colors"
                >
                  <div className="flex items-center justify-between text-xs">
                    <span className="font-mono font-bold text-zinc-200">{neg.id}</span>
                    <span
                      className={`font-mono text-[0.65rem] px-2 py-0.5 rounded ${
                        neg.status === "AGREED"
                          ? "bg-emerald-500/20 text-emerald-400 border border-emerald-500/30"
                          : neg.status === "IN_PROGRESS"
                          ? "bg-cyan-500/20 text-cyan-400 border border-cyan-500/30"
                          : "bg-zinc-800 text-zinc-400"
                      }`}
                    >
                      {neg.status}
                    </span>
                  </div>
                  <div className="mt-2 flex items-center justify-between text-xs font-mono text-zinc-400">
                    <span>Buyer: {neg.buyer_id} ({neg.buyer_personality})</span>
                    <span>Round {neg.current_round} of {neg.max_rounds}</span>
                  </div>
                  {neg.agreed_deal_value_paise ? (
                    <div className="mt-1 text-right text-xs font-mono text-emerald-400 font-semibold">
                      Agreed Deal: ₹{(neg.agreed_deal_value_paise / 100).toLocaleString("en-IN")}
                    </div>
                  ) : null}
                </Link>
              ))}
            </div>
          ) : (
            <EmptyPanel title="No negotiations recorded" />
          )}
        </GlassPanel>
      </div>
    </div>
  );
}
