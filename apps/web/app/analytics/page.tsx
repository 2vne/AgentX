"use client";

import React, { useEffect, useState } from "react";
import Link from "next/link";
import { api } from "@/lib/api";
import { cn } from "@/lib/cn";
import { PixelAvatar, AgentId } from "@/components/pixelcrew/PixelCharacter";
import { ActivityHeatmap } from "@/components/pixelcrew/ActivityHeatmap";

interface AnalyticsPayload {
  summary: {
    total_tasks: number;
    completed_tasks: number;
    escalated_tasks: number;
    waiting_approval: number;
    failed_tasks: number;
    taken_over_tasks: number;
    autonomous_completion_pct: number;
    human_intervention_pct: number;
    avg_resolution_seconds: number;
  };
  per_agent: Record<
    string,
    {
      tasks_assigned: number;
      tasks_completed: number;
      events_count: number;
      resolution_rate_pct: number;
    }
  >;
  heatmap: Record<string, number>;
  financial_outcomes: {
    refunds_processed_paise: number;
    fraud_disputed_paise: number;
    potential_savings_paise: number;
    hours_saved: number;
  };
}

interface WorkflowItem {
  id: string;
  title: string;
  description?: string;
  status: string;
  created_at: string;
  initiator_agent_id: string;
  total_steps?: number;
  completed_steps?: number;
}

interface TimelineEvent {
  id: string;
  agent_id: string;
  message: string;
  timestamp: string;
  speech_bubble?: string;
}

interface TimelineData {
  workflow: WorkflowItem;
  events: TimelineEvent[];
}

export default function AnalyticsPage() {
  const [data, setData] = useState<AnalyticsPayload | null>(null);
  const [workflows, setWorkflows] = useState<WorkflowItem[]>([]);
  const [selectedWorkflowId, setSelectedWorkflowId] = useState<string | null>(null);
  const [timeline, setTimeline] = useState<TimelineData | null>(null);
  const [isLoading, setIsLoading] = useState(true);

  const loadData = async () => {
    setIsLoading(true);
    try {
      const [analyticsRes, workflowsRes] = await Promise.all([
        api.get<AnalyticsPayload>("/api/pixelcrew/analytics"),
        api.get<{ workflows: WorkflowItem[] }>("/api/pixelcrew/workflows?limit=20"),
      ]);
      setData(analyticsRes);
      setWorkflows(workflowsRes.workflows);
    } catch (err) {
      console.error("Failed to load analytics:", err);
    } finally {
      setIsLoading(false);
    }
  };

  useEffect(() => {
    loadData();
  }, []);

  const handleSelectWorkflow = async (wfId: string) => {
    setSelectedWorkflowId(wfId);
    try {
      const res = await api.get<TimelineData>(`/api/pixelcrew/workflows/${wfId}`);
      setTimeline(res);
    } catch (err) {
      console.error("Failed to load workflow timeline:", err);
    }
  };

  const getAgentColor = (agentId: string) => {
    switch (agentId) {
      case "finance": return "#3b82f6";
      case "support": return "#10b981";
      case "operations": return "#8b5cf6";
      case "sales": return "#f59e0b";
      case "risk": return "#ef4444";
      case "human_manager": return "#ec4899";
      default: return "#71717a";
    }
  };

  return (
    <main id="main" className="flex-1 p-4 md:p-8 space-y-6 max-w-[115rem] mx-auto">
      {/* Top Header */}
      <div className="flex flex-col md:flex-row md:items-center justify-between gap-4 rounded-2xl border border-[var(--glass-border)] bg-[var(--glass)] p-5 backdrop-blur-[var(--glass-blur)] shadow-lg">
        <div>
          <div className="flex items-center gap-2.5">
            <span className="text-2xl">📊</span>
            <h1 className="font-[family-name:var(--font-display)] text-2xl font-bold tracking-tight text-[var(--fg)]">
              PixelCrew Observability & Performance
            </h1>
            <span className="rounded-full bg-[var(--primary-soft)] border border-[var(--glass-border)] px-2.5 py-0.5 text-xs font-semibold text-[var(--fg)] pixel-font">
              LIVE METRICS
            </span>
          </div>
          <p className="mt-1 text-xs text-[var(--fg-muted)]">
            Derived directly from actual task execution, event trails, and autonomous approvals in the SQLite ledger.
          </p>
        </div>

        <div className="flex items-center gap-3">
          <Link
            href="/outcomes"
            className="rounded-xl border border-zinc-700 bg-zinc-800/80 px-4 py-2 text-xs font-semibold text-zinc-200 hover:bg-zinc-700 pixel-font"
          >
            💰 FINANCIAL OUTCOMES
          </Link>
          <button
            onClick={loadData}
            className="rounded-xl bg-[var(--primary)] px-4 py-2 text-xs font-bold text-[var(--primary-fg)] hover:opacity-90 pixel-font"
          >
            ↺ REFRESH
          </button>
        </div>
      </div>

      {isLoading || !data ? (
        <div className="py-20 text-center text-sm text-zinc-400 pixel-font">
          Computing team performance metrics...
        </div>
      ) : (
        <>
          {/* Top Scorecard Metrics */}
          <div className="grid grid-cols-2 sm:grid-cols-3 lg:grid-cols-6 gap-3.5">
            <div className="rounded-2xl border-2 border-zinc-800 bg-[#121a17] p-4 shadow-md">
              <span className="text-[0.65rem] text-zinc-500 uppercase pixel-font block">TASKS RECEIVED</span>
              <span className="text-2xl font-extrabold text-zinc-100 font-[family-name:var(--font-display)]">
                {data.summary.total_tasks}
              </span>
            </div>

            <div className="rounded-2xl border-2 border-zinc-800 bg-[#121a17] p-4 shadow-md">
              <span className="text-[0.65rem] text-zinc-500 uppercase pixel-font block">COMPLETED</span>
              <span className="text-2xl font-extrabold text-emerald-400 font-[family-name:var(--font-display)]">
                {data.summary.completed_tasks}
              </span>
            </div>

            <div className="rounded-2xl border-2 border-zinc-800 bg-[#121a17] p-4 shadow-md">
              <span className="text-[0.65rem] text-zinc-500 uppercase pixel-font block">ESCALATIONS</span>
              <span className="text-2xl font-extrabold text-rose-400 font-[family-name:var(--font-display)]">
                {data.summary.escalated_tasks}
              </span>
            </div>

            <div className="rounded-2xl border-2 border-zinc-800 bg-[#121a17] p-4 shadow-md">
              <span className="text-[0.65rem] text-zinc-500 uppercase pixel-font block">AUTONOMOUS RATE</span>
              <span className="text-2xl font-extrabold text-blue-400 font-[family-name:var(--font-display)]">
                {data.summary.autonomous_completion_pct}%
              </span>
            </div>

            <div className="rounded-2xl border-2 border-zinc-800 bg-[#121a17] p-4 shadow-md">
              <span className="text-[0.65rem] text-zinc-500 uppercase pixel-font block">HUMAN INTERVENTION</span>
              <span className="text-2xl font-extrabold text-amber-400 font-[family-name:var(--font-display)]">
                {data.summary.human_intervention_pct}%
              </span>
            </div>

            <div className="rounded-2xl border-2 border-zinc-800 bg-[#121a17] p-4 shadow-md">
              <span className="text-[0.65rem] text-zinc-500 uppercase pixel-font block">AVG RESOLUTION</span>
              <span className="text-2xl font-extrabold text-purple-400 font-[family-name:var(--font-display)]">
                {Math.floor(data.summary.avg_resolution_seconds / 60)}m {data.summary.avg_resolution_seconds % 60}s
              </span>
            </div>
          </div>

          {/* Activity Heatmap */}
          <ActivityHeatmap data={data.heatmap} />

          {/* Per-Agent Breakdown Grid */}
          <div>
            <div className="mb-3 flex items-center justify-between">
              <h3 className="font-bold text-sm text-zinc-100 uppercase tracking-wider pixel-font">
                PER-AGENT PERFORMANCE & WORKLOAD
              </h3>
              <span className="text-[0.65rem] text-zinc-400 pixel-font">6 Active Teammates</span>
            </div>

            <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4">
              {Object.entries(data.per_agent).map(([agentId, stats]) => {
                const color = getAgentColor(agentId);

                return (
                  <div
                    key={agentId}
                    className="rounded-2xl border-2 border-zinc-800 bg-[#121a17] p-5 shadow-md flex items-start gap-4"
                  >
                    <div
                      className="h-12 w-12 rounded-xl border-2 p-1 bg-zinc-950 shrink-0"
                      style={{ borderColor: color }}
                    >
                      <PixelAvatar agentId={agentId as AgentId} color={color} />
                    </div>

                    <div className="flex-1 min-w-0">
                      <div className="flex items-center justify-between">
                        <h4 className="font-bold text-sm text-zinc-100 capitalize">
                          {agentId.replace("_", " ")} Agent
                        </h4>
                        <span className="text-xs font-bold text-emerald-400 pixel-font">
                          {stats.resolution_rate_pct}%
                        </span>
                      </div>

                      <div className="mt-3 grid grid-cols-3 gap-2 text-center text-xs">
                        <div className="rounded bg-zinc-900/80 p-1.5 border border-zinc-800">
                          <span className="text-[0.6rem] text-zinc-500 block pixel-font">Assigned</span>
                          <span className="font-bold text-zinc-200">{stats.tasks_assigned}</span>
                        </div>
                        <div className="rounded bg-zinc-900/80 p-1.5 border border-zinc-800">
                          <span className="text-[0.6rem] text-zinc-500 block pixel-font">Completed</span>
                          <span className="font-bold text-emerald-400">{stats.tasks_completed}</span>
                        </div>
                        <div className="rounded bg-zinc-900/80 p-1.5 border border-zinc-800">
                          <span className="text-[0.6rem] text-zinc-500 block pixel-font">Actions</span>
                          <span className="font-bold text-blue-400">{stats.events_count}</span>
                        </div>
                      </div>
                    </div>
                  </div>
                );
              })}
            </div>
          </div>

          {/* Workflow History & Audit Trail */}
          <div className="rounded-2xl border-2 border-zinc-800 bg-[#121a17] p-5 shadow-2xl">
            <div className="flex items-center justify-between border-b border-zinc-800 pb-3 mb-4">
              <div>
                <h3 className="font-bold text-sm text-zinc-100 uppercase tracking-wider pixel-font">
                  WORKFLOW HISTORY & EXPLAINABLE TRACES
                </h3>
                <p className="text-[0.65rem] text-zinc-400 pixel-font mt-0.5">
                  Select a workflow to audit full step-by-step reasoning, evidence citations, and approvals.
                </p>
              </div>
              <span className="text-xs text-zinc-400 pixel-font">{workflows.length} Workflows</span>
            </div>

            <div className="grid grid-cols-1 lg:grid-cols-12 gap-6">
              {/* Workflows List (5 cols) */}
              <div className="lg:col-span-5 space-y-2.5 max-h-[420px] overflow-y-auto pr-1">
                {workflows.map((wf) => (
                  <div
                    key={wf.id}
                    onClick={() => handleSelectWorkflow(wf.id)}
                    className={cn(
                      "rounded-xl border border-zinc-800 bg-zinc-900/70 p-3 cursor-pointer hover:border-zinc-500 transition-all",
                      selectedWorkflowId === wf.id && "ring-2 ring-emerald-500 bg-zinc-900"
                    )}
                  >
                    <div className="flex items-center justify-between text-[0.65rem] text-zinc-400 pixel-font mb-1">
                      <span>WORKFLOW #{wf.id}</span>
                      <span className="capitalize text-emerald-400 font-bold">{wf.status}</span>
                    </div>
                    <h5 className="font-bold text-xs text-zinc-200">{wf.title}</h5>
                    <p className="text-[0.7rem] text-zinc-400 truncate mt-0.5">{wf.description}</p>
                  </div>
                ))}
              </div>

              {/* Timeline Detail View (7 cols) */}
              <div className="lg:col-span-7 rounded-xl border border-zinc-800 bg-zinc-950/60 p-4 min-h-[350px]">
                {timeline ? (
                  <div className="space-y-4">
                    <div className="border-b border-zinc-800 pb-2">
                      <span className="text-[0.65rem] text-zinc-500 pixel-font">SELECTED WORKFLOW AUDIT TRAIL</span>
                      <h4 className="font-bold text-sm text-zinc-100">{timeline.workflow.title}</h4>
                    </div>

                    {/* Step Events Sequence */}
                    <div className="space-y-2.5 max-h-[300px] overflow-y-auto pr-1">
                      {timeline.events.map((evt) => (
                        <div
                          key={evt.id}
                          className="rounded-lg border border-zinc-800/80 bg-zinc-900/80 p-2.5 text-xs flex items-start gap-2.5"
                        >
                          <span className="text-emerald-400 font-bold pixel-font">✓</span>
                          <div className="flex-1">
                            <div className="flex items-center justify-between text-[0.65rem] mb-0.5">
                              <span className="font-bold capitalize text-zinc-300">
                                {evt.agent_id.replace("_", " ")} Agent
                              </span>
                              <span className="text-zinc-500 pixel-font">
                                {new Date(evt.timestamp).toLocaleTimeString()}
                              </span>
                            </div>
                            <p className="text-zinc-200">{evt.message}</p>
                            {evt.speech_bubble && (
                              <p className="text-[0.65rem] text-emerald-400 italic pixel-font mt-0.5">
                                &ldquo;{evt.speech_bubble}&rdquo;
                              </p>
                            )}
                          </div>
                        </div>
                      ))}
                    </div>
                  </div>
                ) : (
                  <div className="py-24 text-center text-xs text-zinc-500 pixel-font">
                    Select a workflow on the left to inspect its complete step-by-step evidence trail.
                  </div>
                )}
              </div>
            </div>
          </div>
        </>
      )}
    </main>
  );
}
