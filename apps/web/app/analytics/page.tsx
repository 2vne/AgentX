"use client";

import React from "react";
import { GlassPanel, SectionHeading } from "@/components/ui/Glass";
import { Pill } from "@/components/ui/Badge";
import { LoadingPanel, ErrorPanel, EmptyPanel } from "@/components/ui/States";
import { useApi } from "@/lib/useApi";
import type { NegotiationAnalytics, Deal } from "@/lib/types";

export default function AnalyticsPage() {
  const { data: analytics, error, loading } = useApi<NegotiationAnalytics>("/api/analytics/overview");
  const { data: deals } = useApi<Deal[]>("/api/analytics/deals?limit=50");

  return (
    <div className="mx-auto w-full max-w-7xl space-y-8 p-4 lg:p-6">
      <div className="border-b border-zinc-800 pb-5">
        <SectionHeading hint="Real-time commercial intelligence & margin dynamics">
          Commerce Telemetry & Analytics
        </SectionHeading>
        <p className="text-xs text-zinc-400">
          Traceable performance metrics: margin retention, round duration, deal closure rate, and verified order ledger.
        </p>
      </div>

      {loading && !analytics ? <LoadingPanel label="Computing telemetry…" /> : null}
      {error ? <ErrorPanel message={error} /> : null}

      {analytics ? (
        <div className="grid grid-cols-1 gap-6 lg:grid-cols-3">
          {/* Rounds Distribution Histogram */}
          <GlassPanel className="p-6">
            <SectionHeading hint="Number of rounds required to close or conclude negotiations">
              Negotiation Velocity
            </SectionHeading>
            <div className="space-y-2 mt-4 font-mono text-xs">
              {analytics.rounds_distribution?.length ? (
                analytics.rounds_distribution.map((r) => (
                  <div key={r.round} className="flex items-center gap-3">
                    <span className="w-16 text-zinc-400">Round {r.round}:</span>
                    <div className="flex-1 bg-zinc-800 rounded-full h-3 overflow-hidden">
                      <div
                        className="bg-emerald-400 h-full rounded-full transition-all"
                        style={{
                          width: `${Math.min(100, (r.count / Math.max(1, analytics.total_negotiations)) * 100)}%`,
                        }}
                      />
                    </div>
                    <span className="w-8 text-right font-bold text-zinc-200">{r.count}</span>
                  </div>
                ))
              ) : (
                <p className="text-zinc-500">No rounds data.</p>
              )}
            </div>
          </GlassPanel>

          {/* Personality Breakdown */}
          <GlassPanel className="p-6 lg:col-span-2">
            <SectionHeading hint="Comparative performance against all buyer archetypes">
              Buyer Archetype Efficiency Matrix
            </SectionHeading>
            <div className="overflow-x-auto mt-4">
              <table className="w-full text-left font-mono text-xs">
                <thead>
                  <tr className="border-b border-zinc-800 text-zinc-400">
                    <th className="pb-2 font-semibold">Buyer Archetype</th>
                    <th className="pb-2 font-semibold">Total Sessions</th>
                    <th className="pb-2 font-semibold">Agreed Deals</th>
                    <th className="pb-2 font-semibold">Avg Rounds</th>
                    <th className="pb-2 font-semibold text-right">Closure Rate</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-zinc-800/60">
                  {analytics.personality_breakdown?.map((p) => (
                    <tr key={p.personality}>
                      <td className="py-2.5 font-bold capitalize text-zinc-200">
                        {p.personality.replace("_", " ")}
                      </td>
                      <td className="py-2.5 text-zinc-400">{p.total}</td>
                      <td className="py-2.5 text-emerald-400 font-semibold">{p.agreed}</td>
                      <td className="py-2.5 text-zinc-300">{p.avg_rounds}</td>
                      <td className="py-2.5 text-right font-bold text-zinc-100">
                        {(p.deal_rate * 100).toFixed(1)}%
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </GlassPanel>
        </div>
      ) : null}

      {/* Closed Deals Ledger */}
      <GlassPanel className="p-6">
        <SectionHeading hint="Every closed order with exact verified margin calculation">
          Confirmed Deals & Orders Ledger
        </SectionHeading>

        {deals && deals.length > 0 ? (
          <div className="overflow-x-auto mt-4">
            <table className="w-full text-left font-mono text-xs">
              <thead>
                <tr className="border-b border-zinc-800 text-zinc-400">
                  <th className="pb-3 font-semibold">Deal ID</th>
                  <th className="pb-3 font-semibold">Negotiation Reference</th>
                  <th className="pb-3 font-semibold">Buyer ID</th>
                  <th className="pb-3 font-semibold">Deal Value</th>
                  <th className="pb-3 font-semibold">Profit Retained</th>
                  <th className="pb-3 font-semibold">Margin %</th>
                  <th className="pb-3 font-semibold text-right">Timestamp</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-zinc-800/60">
                {deals.map((d) => (
                  <tr key={d.id} className="hover:bg-zinc-800/30">
                    <td className="py-3 font-bold text-zinc-200">{d.id}</td>
                    <td className="py-3 text-cyan-400">{d.negotiation_id}</td>
                    <td className="py-3 text-zinc-300">{d.buyer_id}</td>
                    <td className="py-3 font-bold text-emerald-400">
                      ₹{(d.total_paise / 100).toLocaleString("en-IN")}
                    </td>
                    <td className="py-3 font-semibold text-zinc-200">
                      ₹{(d.profit_paise / 100).toLocaleString("en-IN")}
                    </td>
                    <td className="py-3">
                      <Pill tone="info">{(d.margin_pct * 100).toFixed(1)}%</Pill>
                    </td>
                    <td className="py-3 text-right text-zinc-500 text-[0.7rem]">
                      {new Date(d.created_at).toLocaleString("en-IN")}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        ) : (
          <EmptyPanel title="No deals closed yet" />
        )}
      </GlassPanel>
    </div>
  );
}
