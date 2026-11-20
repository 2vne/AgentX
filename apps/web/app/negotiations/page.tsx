"use client";

import React, { useState } from "react";
import { GlassPanel, SectionHeading } from "@/components/ui/Glass";
import { Pill } from "@/components/ui/Badge";
import { LoadingPanel, ErrorPanel, EmptyPanel } from "@/components/ui/States";
import { useApi } from "@/lib/useApi";
import type { Negotiation } from "@/lib/types";

export default function LiveNegotiationsPage() {
  const { data: negotiations, error, loading, reload } =
    useApi<Negotiation[]>("/api/negotiations?limit=100");

  const [selectedNegId, setSelectedNegId] = useState<string | null>(null);
  const [filterStatus, setFilterStatus] = useState<string>("ALL");

  // Fetch full details of selected negotiation including rounds
  const { data: detailData } = useApi<Negotiation>(
    selectedNegId ? `/api/negotiations/${selectedNegId}` : ""
  );

  const filtered = negotiations?.filter((n) => {
    if (filterStatus === "ALL") return true;
    return n.status === filterStatus;
  });

  return (
    <div className="mx-auto w-full max-w-7xl space-y-6 p-4 lg:p-6">
      {/* Header */}
      <div className="flex flex-col justify-between gap-4 border-b border-zinc-800 pb-5 sm:flex-row sm:items-center">
        <div>
          <SectionHeading hint="Real-time multi-round machine commerce ledger">
            Live Negotiations
          </SectionHeading>
          <p className="text-xs text-zinc-400">
            Inspect active and historical autonomous deals, counteroffers, round progressions, and policy checks.
          </p>
        </div>

        <div className="flex items-center gap-2">
          {["ALL", "IN_PROGRESS", "AGREED", "REJECTED", "WALKED_AWAY"].map((st) => (
            <button
              key={st}
              onClick={() => setFilterStatus(st)}
              className={`rounded px-2.5 py-1 text-xs font-mono transition-colors ${
                filterStatus === st
                  ? "bg-emerald-500/20 text-emerald-300 border border-emerald-500/40"
                  : "bg-zinc-900 text-zinc-400 hover:text-zinc-200"
              }`}
            >
              {st}
            </button>
          ))}
          <button
            onClick={() => reload()}
            className="rounded border border-zinc-700 bg-zinc-800 px-2.5 py-1 text-xs font-mono text-zinc-300 hover:bg-zinc-700"
          >
            ↻ Refresh
          </button>
        </div>
      </div>

      {loading && !negotiations ? <LoadingPanel label="Loading negotiations…" /> : null}
      {error ? <ErrorPanel message={error} /> : null}

      <div className="grid grid-cols-1 gap-6 lg:grid-cols-[1fr_26rem]">
        {/* Table of Negotiations */}
        <GlassPanel className="p-4 overflow-x-auto">
          {filtered && filtered.length > 0 ? (
            <table className="w-full text-left text-xs font-mono">
              <thead>
                <tr className="border-b border-zinc-800 text-zinc-400">
                  <th className="pb-3 font-semibold">Negotiation ID</th>
                  <th className="pb-3 font-semibold">Buyer & Archetype</th>
                  <th className="pb-3 font-semibold">Status</th>
                  <th className="pb-3 font-semibold">Rounds</th>
                  <th className="pb-3 font-semibold">Agreed Value</th>
                  <th className="pb-3 font-semibold text-right">Action</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-zinc-800/60">
                {filtered.map((neg) => (
                  <tr
                    key={neg.id}
                    onClick={() => setSelectedNegId(neg.id)}
                    className={`cursor-pointer transition-colors hover:bg-zinc-800/40 ${
                      selectedNegId === neg.id ? "bg-zinc-800/60" : ""
                    }`}
                  >
                    <td className="py-3 font-bold text-zinc-200">{neg.id}</td>
                    <td className="py-3">
                      <span className="text-zinc-300 block">{neg.buyer_id}</span>
                      <span className="text-[0.65rem] text-zinc-500 capitalize">
                        {neg.buyer_personality}
                      </span>
                    </td>
                    <td className="py-3">
                      <span
                        className={`inline-block px-2 py-0.5 rounded text-[0.65rem] font-bold ${
                          neg.status === "AGREED"
                            ? "bg-emerald-500/20 text-emerald-400 border border-emerald-500/40"
                            : neg.status === "IN_PROGRESS"
                            ? "bg-cyan-500/20 text-cyan-400 border border-cyan-500/40"
                            : "bg-zinc-800 text-zinc-400 border border-zinc-700"
                        }`}
                      >
                        {neg.status}
                      </span>
                    </td>
                    <td className="py-3 text-zinc-400">
                      {neg.current_round} / {neg.max_rounds}
                    </td>
                    <td className="py-3 font-semibold text-zinc-200">
                      {neg.agreed_deal_value_paise
                        ? `₹${(neg.agreed_deal_value_paise / 100).toLocaleString("en-IN")}`
                        : "—"}
                    </td>
                    <td className="py-3 text-right">
                      <button
                        onClick={(e) => {
                          e.stopPropagation();
                          setSelectedNegId(neg.id);
                        }}
                        className="rounded border border-zinc-700 px-2 py-1 text-[0.65rem] hover:bg-zinc-700 text-zinc-300"
                      >
                        Inspect →
                      </button>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          ) : (
            <EmptyPanel title="No negotiations match current filter" />
          )}
        </GlassPanel>

        {/* Selected Negotiation Rounds Drawer */}
        <div className="space-y-4">
          {selectedNegId && detailData ? (
            <GlassPanel className="p-5 border-l-4 border-l-cyan-400 space-y-4">
              <div className="flex items-center justify-between border-b border-zinc-800 pb-3">
                <div>
                  <h3 className="font-mono text-sm font-bold text-zinc-100">{detailData.id}</h3>
                  <p className="text-[0.7rem] text-zinc-400 font-mono">
                    Buyer: {detailData.buyer_id} ({detailData.buyer_personality})
                  </p>
                </div>
                <Pill tone={detailData.status === "AGREED" ? "info" : "muted"}>
                  {detailData.status}
                </Pill>
              </div>

              {/* Rounds Timeline */}
              <div className="space-y-3 max-h-[36rem] overflow-y-auto pr-1">
                <p className="text-xs font-mono uppercase text-zinc-500 font-bold tracking-wider">
                  Dialogue History ({detailData.rounds?.length ?? 0} Rounds)
                </p>

                {detailData.rounds && detailData.rounds.length > 0 ? (
                  detailData.rounds.map((round) => (
                    <div
                      key={round.id}
                      className="rounded-lg border border-zinc-800 bg-zinc-900/60 p-3 space-y-2 text-xs font-mono"
                    >
                      <div className="flex items-center justify-between border-b border-zinc-800/60 pb-1.5">
                        <span className="font-bold text-zinc-400">Round {round.round_num}</span>
                        <span className="text-[0.65rem] px-1.5 py-0.5 rounded bg-zinc-800 text-zinc-300">
                          {round.seller_decision}
                        </span>
                      </div>

                      {/* Buyer Message */}
                      <div className="rounded bg-zinc-950/60 p-2 text-zinc-300">
                        <div className="text-[0.65rem] text-cyan-400 uppercase font-semibold">
                          Buyer ({round.buyer_action}):
                        </div>
                        <p className="mt-0.5 text-zinc-300 italic">&ldquo;{round.buyer_message}&rdquo;</p>
                        {round.buyer_offer_paise > 0 ? (
                          <div className="mt-1 text-right text-[0.7rem] text-cyan-300">
                            Offered: ₹{(round.buyer_offer_paise / 100).toLocaleString("en-IN")}
                          </div>
                        ) : null}
                      </div>

                      {/* Manipulation Tag */}
                      {round.manipulation_flags && round.manipulation_flags.length > 0 ? (
                        <div className="rounded border border-amber-500/40 bg-amber-950/20 p-2 text-amber-300 text-[0.65rem]">
                          <span className="font-bold">⚠️ Adversarial Flags: </span>
                          {round.manipulation_flags.join(", ")}
                        </div>
                      ) : null}

                      {/* Seller Response */}
                      <div className="rounded bg-emerald-950/20 border border-emerald-900/40 p-2 text-zinc-200">
                        <div className="text-[0.65rem] text-emerald-400 uppercase font-semibold">
                          Seller Agent Response:
                        </div>
                        <p className="mt-0.5 text-emerald-200">{round.seller_response}</p>
                        {round.seller_counteroffer_paise > 0 ? (
                          <div className="mt-1 text-right text-[0.7rem] text-emerald-400 font-bold">
                            Counter: ₹{(round.seller_counteroffer_paise / 100).toLocaleString("en-IN")}
                          </div>
                        ) : null}
                      </div>

                      {/* Policy Check Stamp */}
                      <div className="flex items-center justify-between text-[0.65rem] text-zinc-500 pt-1">
                        <span>Margin: {round.policy_validation?.minimum_margin_respected ? "✓ OK" : "✗ VIOLATION"}</span>
                        <span>Stock: {round.policy_validation?.inventory_available ? "✓ OK" : "✗ EXHAUSTED"}</span>
                        <span>Policy: {round.policy_validation?.valid ? "✓ VERIFIED" : "✗ INVALID"}</span>
                      </div>
                    </div>
                  ))
                ) : (
                  <p className="text-xs text-zinc-500">No rounds recorded yet for this negotiation.</p>
                )}
              </div>
            </GlassPanel>
          ) : (
            <GlassPanel className="p-8 text-center text-xs font-mono text-zinc-500">
              Select a negotiation from the list to inspect its full multi-round interaction history and policy audits.
            </GlassPanel>
          )}
        </div>
      </div>
    </div>
  );
}
