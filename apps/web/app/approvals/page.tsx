"use client";

import React, { useEffect, useState } from "react";
import Link from "next/link";
import { api } from "@/lib/api";
import { cn } from "@/lib/cn";
import { PixelAvatar, AgentId } from "@/components/pixelcrew/PixelCharacter";

interface ApprovalItem {
  id: string;
  task_id: string;
  workflow_id: string;
  requested_by_agent: string;
  action_kind: string;
  amount_paise: number;
  reason: string;
  risk_level: "low" | "medium" | "high" | "critical";
  policy_limit_paise: number;
  status: "pending" | "approved" | "rejected" | "taken_over";
  params: Record<string, unknown>;
  evidence: Array<{ key: string; value: string }>;
  created_at: string;
  decided_at?: string | null;
  decided_by?: string | null;
  decision_notes?: string | null;
}

export default function ApprovalsPage() {
  const [approvals, setApprovals] = useState<ApprovalItem[]>([]);
  const [isLoading, setIsLoading] = useState(true);
  const [rejectingApprovalId, setRejectingApprovalId] = useState<string | null>(null);
  const [rejectNotes, setRejectNotes] = useState("");
  const [statusMessage, setStatusMessage] = useState<string | null>(null);

  const loadApprovals = async () => {
    setIsLoading(true);
    try {
      const res = await api.get<{ approvals: ApprovalItem[] }>("/api/pixelcrew/approvals");
      setApprovals(res.approvals);
    } catch (err) {
      console.error("Failed to load approvals:", err);
    } finally {
      setIsLoading(false);
    }
  };

  useEffect(() => {
    loadApprovals();
  }, []);

  const handleDecision = async (approvalId: string, decision: "approve" | "reject" | "takeover", notes: string = "") => {
    try {
      await api.post(`/api/pixelcrew/approvals/${approvalId}/decision`, {
        decision,
        notes: notes || `Decided by Human Manager (${decision})`,
      });
      setStatusMessage(`Successfully processed ${decision.toUpperCase()} on approval #${approvalId}`);
      setRejectingApprovalId(null);
      setRejectNotes("");
      loadApprovals();
    } catch (err) {
      console.error("Decision failed:", err);
      setStatusMessage(`Error processing decision.`);
    }
  };

  const getRiskBadge = (level: string) => {
    switch (level.toLowerCase()) {
      case "high":
      case "critical":
        return "bg-rose-500/20 text-rose-400 border-rose-500/40";
      case "medium":
        return "bg-amber-500/20 text-amber-400 border-amber-500/40";
      default:
        return "bg-emerald-500/20 text-emerald-400 border-emerald-500/40";
    }
  };

  return (
    <main id="main" className="flex-1 p-4 md:p-8 space-y-6 max-w-[115rem] mx-auto">
      {/* Header */}
      <div className="flex flex-col md:flex-row md:items-center justify-between gap-4 rounded-2xl border border-[var(--glass-border)] bg-[var(--glass)] p-5 backdrop-blur-[var(--glass-blur)] shadow-lg">
        <div>
          <div className="flex items-center gap-2.5">
            <span className="rounded bg-rose-500/20 border border-rose-500/40 px-2 py-0.5 text-xs font-bold text-rose-400 font-mono">
              REVIEW REQUIRED
            </span>
            <h1 className="font-[family-name:var(--font-display)] text-2xl font-bold tracking-tight text-[var(--fg)]">
              Human Manager Approval Center
            </h1>
            <span className="rounded-full bg-amber-500/20 border border-amber-500/40 px-2.5 py-0.5 text-xs font-bold text-amber-400 pixel-font">
              {approvals.length} PENDING DECISION
            </span>
          </div>
          <p className="mt-1 text-xs text-[var(--fg-muted)]">
            AI agents propose and stage high-value operations. Human managers retain final authority to approve, reject, or take over.
          </p>
        </div>

        <div className="flex items-center gap-3">
          <Link
            href="/office"
            className="rounded-xl border border-zinc-700 bg-zinc-800/80 px-4 py-2 text-xs font-semibold text-zinc-200 hover:bg-zinc-700 pixel-font"
          >
            BACK TO OFFICE
          </Link>
          <button
            onClick={loadApprovals}
            className="rounded-xl bg-[var(--primary)] px-4 py-2 text-xs font-bold text-[var(--primary-fg)] hover:opacity-90 pixel-font"
          >
            REFRESH
          </button>
        </div>
      </div>

      {/* Notification Banner */}
      {statusMessage && (
        <div className="flex items-center justify-between rounded-xl border border-emerald-800 bg-emerald-950/60 px-4 py-2.5 text-xs text-emerald-300">
          <span>{statusMessage}</span>
          <button onClick={() => setStatusMessage(null)} className="text-emerald-400 hover:text-white font-mono">Dismiss</button>
        </div>
      )}

      {/* Approvals List */}
      {isLoading ? (
        <div className="py-20 text-center text-sm text-zinc-400 pixel-font">
          Loading pending approvals from AI agents...
        </div>
      ) : approvals.length === 0 ? (
        <div className="rounded-2xl border-2 border-dashed border-zinc-800 p-12 text-center bg-zinc-900/20">
          <span className="text-xs uppercase tracking-wider text-emerald-400 mb-2 block font-mono">STATUS: OK</span>
          <h3 className="font-bold text-lg text-zinc-200">All Operations Clear</h3>
          <p className="mt-1 text-xs text-zinc-400 max-w-md mx-auto">
            No pending human approvals. High-value transactions or risk-flagged actions will appear here for review.
          </p>
          <Link
            href="/office"
            className="mt-4 inline-block rounded-xl bg-[var(--primary)] px-4 py-2 text-xs font-bold text-[var(--primary-fg)] pixel-font"
          >
            Start Demo from Office
          </Link>
        </div>
      ) : (
        <div className="space-y-6">
          {approvals.map((appr) => {
            const amountRupees = (appr.amount_paise / 100).toLocaleString("en-IN", {
              minimumFractionDigits: 2,
            });
            const limitRupees = (appr.policy_limit_paise / 100).toLocaleString("en-IN");

            return (
              <div
                key={appr.id}
                className="rounded-2xl border-2 border-zinc-800 bg-[#121a17] p-6 shadow-2xl relative overflow-hidden"
              >
                {/* Accent Ribbon */}
                <div className="absolute top-0 left-0 right-0 h-1 bg-gradient-to-r from-amber-500 via-rose-500 to-purple-500" />

                {/* Card Top: Requesting Agent & Action Kind */}
                <div className="flex flex-wrap items-center justify-between gap-3 border-b border-zinc-800 pb-4">
                  <div className="flex items-center gap-3">
                    <div className="h-10 w-10 rounded-xl border p-1 bg-zinc-950 border-purple-500">
                      <PixelAvatar agentId={appr.requested_by_agent as AgentId} color="#8b5cf6" />
                    </div>
                    <div>
                      <div className="flex items-center gap-2">
                        <span className="text-xs font-bold text-purple-400 uppercase pixel-font">
                          {appr.requested_by_agent.toUpperCase()} AGENT REQUESTS
                        </span>
                        <span className="rounded bg-zinc-800 px-2 py-0.5 text-[0.65rem] text-zinc-300 pixel-font">
                          ID: {appr.id}
                        </span>
                      </div>
                      <h3 className="text-base font-bold text-zinc-100 capitalize">
                        {appr.action_kind.replace("_", " ")}
                      </h3>
                    </div>
                  </div>

                  <div className="flex items-center gap-2">
                    <span
                      className={cn(
                        "rounded border px-2.5 py-1 text-xs font-bold uppercase tracking-wider pixel-font",
                        getRiskBadge(appr.risk_level)
                      )}
                    >
                      {appr.risk_level} RISK
                    </span>
                    <span className="text-xs text-zinc-500 pixel-font">
                      {new Date(appr.created_at).toLocaleTimeString()}
                    </span>
                  </div>
                </div>

                {/* Amount & Policy Threshold Banner */}
                <div className="my-5 rounded-xl border border-amber-900/40 bg-amber-950/20 p-4 flex flex-col sm:flex-row sm:items-center justify-between gap-4">
                  <div>
                    <span className="text-[0.65rem] font-bold uppercase text-amber-500 pixel-font block">
                      TRANSACTION / REFUND AMOUNT
                    </span>
                    <span className="text-3xl font-extrabold text-zinc-100 font-[family-name:var(--font-display)]">
                      ₹{amountRupees}
                    </span>
                  </div>

                  <div className="rounded-lg bg-zinc-900/80 border border-zinc-800 p-2.5 text-right sm:text-left">
                    <span className="text-[0.65rem] uppercase text-zinc-400 pixel-font block">
                      AUTONOMOUS THRESHOLD
                    </span>
                    <span className="text-xs font-bold text-amber-400 pixel-font">
                      ₹{limitRupees} Policy Cap Exceeded
                    </span>
                  </div>
                </div>

                {/* Reason & Evidence Grid */}
                <div className="space-y-4">
                  <div>
                    <span className="text-[0.65rem] font-bold uppercase text-zinc-500 pixel-font block mb-1">
                      JUSTIFICATION & REASONING:
                    </span>
                    <p className="text-xs text-zinc-200 leading-relaxed bg-zinc-900/60 p-3 rounded-xl border border-zinc-800">
                      {appr.reason}
                    </p>
                  </div>

                  {/* Supporting Evidence Citations */}
                  {appr.evidence && appr.evidence.length > 0 && (
                    <div>
                      <span className="text-[0.65rem] font-bold uppercase text-zinc-500 pixel-font block mb-2">
                        SUPPORTING FINANCIAL EVIDENCE & CITATIONS:
                      </span>
                      <div className="grid grid-cols-1 sm:grid-cols-3 gap-2.5">
                        {appr.evidence.map((ev, i) => (
                          <div
                            key={i}
                            className="rounded-lg border border-zinc-800 bg-zinc-900/70 p-2.5 text-xs"
                          >
                            <span className="text-[0.65rem] text-zinc-500 pixel-font block">
                              {ev.key}
                            </span>
                            <span className="font-semibold text-emerald-400 pixel-font">
                              {ev.value}
                            </span>
                          </div>
                        ))}
                      </div>
                    </div>
                  )}
                </div>

                {/* Decision Actions Bar */}
                <div className="mt-6 flex flex-wrap items-center justify-between gap-3 pt-4 border-t border-zinc-800">
                  <div className="flex items-center gap-2">
                    <span className="text-xs text-zinc-400 pixel-font">
                      AI RECOMMENDATION:
                    </span>
                    <span className="rounded bg-emerald-950 border border-emerald-800 px-2 py-0.5 text-xs font-bold text-emerald-300 pixel-font">
                      APPROVE WITH HUMAN VERIFICATION
                    </span>
                  </div>

                  <div className="flex flex-wrap items-center gap-2.5">
                    {/* Approve Button */}
                    <button
                      onClick={() => handleDecision(appr.id, "approve")}
                      className="rounded-xl bg-emerald-600 px-5 py-2 text-xs font-bold text-white shadow-lg hover:bg-emerald-500 transition-all pixel-font"
                    >
                      APPROVE OPERATION
                    </button>

                    {/* Reject Button */}
                    <button
                      onClick={() => setRejectingApprovalId(appr.id)}
                      className="rounded-xl bg-rose-900/80 border border-rose-700 px-4 py-2 text-xs font-bold text-rose-200 hover:bg-rose-800 transition-all pixel-font"
                    >
                      REJECT
                    </button>

                    {/* Take Over Button */}
                    <button
                      onClick={() => handleDecision(appr.id, "takeover", "Manager took direct control of dispute")}
                      className="rounded-xl bg-amber-600 px-4 py-2 text-xs font-bold text-black hover:bg-amber-500 transition-all pixel-font"
                    >
                      TAKE OVER
                    </button>
                  </div>
                </div>
              </div>
            );
          })}
        </div>
      )}

      {/* Rejection Notes Modal */}
      {rejectingApprovalId && (
        <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/80 p-4 backdrop-blur-sm">
          <div className="w-full max-w-md rounded-2xl border-2 border-zinc-800 bg-[#121a17] p-6 shadow-2xl">
            <h3 className="font-bold text-base text-zinc-100 mb-2">
              Reject Operation #{rejectingApprovalId}
            </h3>
            <p className="text-xs text-zinc-400 mb-4">
              Please provide reasoning for rejection. The Support Agent will notify the customer accordingly.
            </p>

            <textarea
              rows={3}
              placeholder="e.g. Transaction confirmed valid by customer over phone; policy exception denied."
              value={rejectNotes}
              onChange={(e) => setRejectNotes(e.target.value)}
              className="w-full rounded-lg border border-zinc-700 bg-zinc-900 p-3 text-xs text-zinc-100 placeholder-zinc-500 focus:outline-none focus:ring-1 focus:ring-rose-500"
            />

            <div className="mt-4 flex justify-end gap-2">
              <button
                onClick={() => setRejectingApprovalId(null)}
                className="rounded-lg border border-zinc-700 bg-zinc-800 px-3 py-1.5 text-xs text-zinc-300 hover:bg-zinc-700"
              >
                Cancel
              </button>
              <button
                onClick={() => handleDecision(rejectingApprovalId, "reject", rejectNotes)}
                className="rounded-lg bg-rose-600 px-4 py-1.5 text-xs font-bold text-white hover:bg-rose-500 pixel-font"
              >
                CONFIRM REJECTION
              </button>
            </div>
          </div>
        </div>
      )}
    </main>
  );
}
