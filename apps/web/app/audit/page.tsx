"use client";

import React, { useState } from "react";
import { GlassPanel, SectionHeading } from "@/components/ui/Glass";
import { LoadingPanel, ErrorPanel, EmptyPanel } from "@/components/ui/States";
import { useApi } from "@/lib/useApi";
import type { AuditLog } from "@/lib/types";

export default function AuditCompliancePage() {
  const { data: auditLogs, error, loading, reload } = useApi<AuditLog[]>("/api/audit?limit=150");

  const [selectedEventType, setSelectedEventType] = useState<string>("ALL");
  const [search, setSearch] = useState<string>("");
  const [expandedLogId, setExpandedLogId] = useState<string | null>(null);

  const eventTypes = [
    "ALL",
    "NEGOTIATION_INITIATED",
    "MANIPULATION_ATTEMPT_DETECTED",
    "DEAL_CLOSED",
    "CATEGORY_POLICY_UPDATED",
    "GLOBAL_POLICY_UPDATED",
  ];

  const filtered = auditLogs?.filter((log) => {
    const matchesType = selectedEventType === "ALL" || log.event_type === selectedEventType;
    const matchesSearch =
      search === "" ||
      log.entity_id.toLowerCase().includes(search.toLowerCase()) ||
      log.event_type.toLowerCase().includes(search.toLowerCase()) ||
      log.actor.toLowerCase().includes(search.toLowerCase());
    return matchesType && matchesSearch;
  });

  return (
    <div className="mx-auto w-full max-w-7xl space-y-6 p-4 lg:p-6">
      <div className="flex flex-col justify-between gap-4 border-b border-zinc-800 pb-5 sm:flex-row sm:items-center">
        <div>
          <SectionHeading hint="Immutable compliance log & algorithmic decision trail">
            Audit & Compliance
          </SectionHeading>
          <p className="text-xs text-zinc-400">
            Every negotiation event, manipulation detection, price calculation, policy check, and deal closure is permanently logged.
          </p>
        </div>

        <button
          onClick={() => reload()}
          className="rounded border border-zinc-700 bg-zinc-800 px-3 py-1.5 text-xs font-mono text-zinc-300 hover:bg-zinc-700"
        >
          ↻ Refresh Audit Ledger
        </button>
      </div>

      {/* Filter Bar */}
      <div className="flex flex-wrap items-center justify-between gap-3 font-mono text-xs">
        <input
          type="text"
          placeholder="Filter by entity ID or actor…"
          value={search}
          onChange={(e) => setSearch(e.target.value)}
          className="rounded border border-zinc-700 bg-zinc-900 px-3 py-1.5 text-zinc-200 placeholder:text-zinc-600 focus:border-emerald-500"
        />

        <div className="flex items-center gap-1.5 overflow-x-auto">
          {eventTypes.map((et) => (
            <button
              key={et}
              onClick={() => setSelectedEventType(et)}
              className={`rounded px-2.5 py-1 text-[0.65rem] transition-colors ${
                selectedEventType === et
                  ? "bg-cyan-500/20 text-cyan-300 border border-cyan-500/40"
                  : "bg-zinc-900 text-zinc-400 hover:text-zinc-200"
              }`}
            >
              {et}
            </button>
          ))}
        </div>
      </div>

      {loading && !auditLogs ? <LoadingPanel label="Loading audit trail…" /> : null}
      {error ? <ErrorPanel message={error} /> : null}

      {/* Audit Logs List */}
      <GlassPanel className="p-4 overflow-x-auto">
        {filtered && filtered.length > 0 ? (
          <table className="w-full text-left font-mono text-xs">
            <thead>
              <tr className="border-b border-zinc-800 text-zinc-400">
                <th className="pb-3 font-semibold">Event Type</th>
                <th className="pb-3 font-semibold">Entity Reference</th>
                <th className="pb-3 font-semibold">Actor</th>
                <th className="pb-3 font-semibold">Timestamp</th>
                <th className="pb-3 font-semibold text-right">Payload</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-zinc-800/60">
              {filtered.map((log) => {
                const isExpanded = expandedLogId === log.id;
                return (
                  <React.Fragment key={log.id}>
                    <tr
                      onClick={() => setExpandedLogId(isExpanded ? null : log.id)}
                      className="cursor-pointer hover:bg-zinc-800/30 transition-colors"
                    >
                      <td className="py-3">
                        <span
                          className={`inline-block px-2 py-0.5 rounded text-[0.65rem] font-bold ${
                            log.event_type.includes("MANIPULATION")
                              ? "bg-amber-500/20 text-amber-400 border border-amber-500/40"
                              : log.event_type.includes("DEAL")
                              ? "bg-emerald-500/20 text-emerald-400 border border-emerald-500/40"
                              : "bg-zinc-800 text-zinc-300"
                          }`}
                        >
                          {log.event_type}
                        </span>
                      </td>
                      <td className="py-3 font-bold text-zinc-200">{log.entity_id}</td>
                      <td className="py-3 text-zinc-400 capitalize">{log.actor}</td>
                      <td className="py-3 text-zinc-500 text-[0.7rem]">
                        {new Date(log.created_at).toLocaleString("en-IN")}
                      </td>
                      <td className="py-3 text-right">
                        <button className="text-[0.7rem] text-cyan-400 hover:underline">
                          {isExpanded ? "Hide Details [-]" : "View JSON [+]"}
                        </button>
                      </td>
                    </tr>
                    {isExpanded ? (
                      <tr>
                        <td colSpan={5} className="bg-zinc-950/80 p-4">
                          <div className="rounded border border-zinc-800 bg-zinc-900/90 p-3 text-[0.7rem] text-emerald-300 overflow-x-auto max-h-60">
                            <pre>{JSON.stringify(log.payload, null, 2)}</pre>
                          </div>
                        </td>
                      </tr>
                    ) : null}
                  </React.Fragment>
                );
              })}
            </tbody>
          </table>
        ) : (
          <EmptyPanel title="No audit events found matching filters" />
        )}
      </GlassPanel>
    </div>
  );
}
