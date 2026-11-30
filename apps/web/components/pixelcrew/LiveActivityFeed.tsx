"use client";

import React, { useState } from "react";
import { cn } from "@/lib/cn";
import { PixelAvatar, AgentId } from "./PixelCharacter";

export interface AgentEventItem {
  id: string;
  timestamp: string;
  agent_id: string;
  type: string;
  message: string;
  task_id?: string | null;
  workflow_id?: string | null;
  speech_bubble?: string | null;
  metadata?: Record<string, unknown>;
}

interface LiveActivityFeedProps {
  events: AgentEventItem[];
  isConnected: boolean;
  className?: string;
}

export function LiveActivityFeed({ events, isConnected, className }: LiveActivityFeedProps) {
  const [filter, setFilter] = useState<string>("all");

  const filteredEvents = events.filter((e) => {
    if (filter === "approvals") return e.type.includes("approval");
    if (filter === "delegations") return e.type === "delegated";
    if (filter === "actions") return e.type.includes("action") || e.type.includes("completed");
    return true;
  });

  const getAgentColor = (agentId: string) => {
    switch (agentId) {
      case "negotiation":
        return "#3b82f6";
      case "pricing":
        return "#10b981";
      case "inventory":
        return "#f59e0b";
      case "security":
        return "#ef4444";
      case "analytics":
        return "#8b5cf6";
      default:
        return "#71717a";
    }
  };

  const getEventTypeBadge = (type: string) => {
    switch (type) {
      case "task_started":
        return { label: "INTAKE", bg: "border-blue-500/30 bg-blue-500/10 text-blue-400" };
      case "delegated":
        return { label: "DELEGATED", bg: "border-purple-500/30 bg-purple-500/10 text-purple-400" };
      case "tool_called":
        return { label: "ANALYZING", bg: "border-sky-500/30 bg-sky-500/10 text-sky-400" };
      case "approval_required":
        return { label: "APPROVAL NEEDED", bg: "border-amber-500/30 bg-amber-500/10 text-amber-400 font-medium" };
      case "approval_granted":
        return { label: "APPROVED", bg: "border-emerald-500/30 bg-emerald-500/10 text-emerald-400" };
      case "action_completed":
        return { label: "EXECUTED", bg: "border-blue-500/30 bg-blue-500/10 text-blue-400" };
      case "task_completed":
        return { label: "RESOLVED", bg: "border-emerald-500/30 bg-emerald-500/10 text-emerald-400" };
      case "escalated":
        return { label: "ESCALATED", bg: "border-rose-500/30 bg-rose-500/10 text-rose-400" };
      default:
        return { label: type.toUpperCase(), bg: "border-zinc-700 bg-zinc-800 text-zinc-300" };
    }
  };

  return (
    <div className={cn("border border-slate-700/80 bg-slate-900 p-4 shadow-md rounded-lg flex flex-col select-none", className)}>
      {/* Header */}
      <div className="flex items-center justify-between border-b border-zinc-800 pb-3">
        <div className="flex items-center gap-2">
          <span className={cn("h-2 w-2 rounded-full", isConnected ? "bg-emerald-500" : "bg-amber-500")} />
          <h3 className="font-semibold text-xs text-slate-100 uppercase tracking-wider">
            Activity Stream
          </h3>
        </div>
        <span className="border border-zinc-700 bg-zinc-900 px-1.5 py-0.5 text-[0.6rem] text-zinc-400 pixel-font">
          {isConnected ? "CONNECTED" : "OFFLINE"}
        </span>
      </div>

      {/* Filter Tabs */}
      <div className="flex gap-1 py-2.5 border-b-2 border-zinc-800">
        {[
          { id: "all", label: "All" },
          { id: "approvals", label: "Approvals" },
          { id: "delegations", label: "Delegations" },
          { id: "actions", label: "Actions" },
        ].map((tab) => (
          <button
            key={tab.id}
            onClick={() => setFilter(tab.id)}
            className={cn(
              "px-2 py-1 text-[0.6rem] font-bold pixel-font border transition-all",
              filter === tab.id
                ? "border-[#00ff66] bg-[#00ff66] text-black shadow-[1px_1px_0px_#000]"
                : "border-zinc-800 bg-zinc-900 text-zinc-400 hover:border-zinc-600 hover:text-white"
            )}
          >
            {tab.label}
          </button>
        ))}
      </div>

      {/* Events List */}
      <div className="mt-3 flex-1 overflow-y-auto space-y-2.5 max-h-[480px] pr-1">
        {filteredEvents.length === 0 ? (
          <div className="py-8 text-center text-xs text-zinc-500 pixel-font">
            No events recorded yet. Click [RUN DEMO] to watch the team work.
          </div>
        ) : (
          filteredEvents.map((evt) => {
            const badge = getEventTypeBadge(evt.type);
            const color = getAgentColor(evt.agent_id);
            const timeStr = new Date(evt.timestamp).toLocaleTimeString([], {
              hour: "2-digit",
              minute: "2-digit",
              second: "2-digit",
            });

            return (
              <div
                key={evt.id}
                className="group relative border-2 border-zinc-800 bg-[#0a1017] p-2.5 hover:border-[#00f0ff] transition-all shadow-[2px_2px_0px_#000]"
              >
                <div className="flex items-start gap-2.5">
                  <div
                    className="h-8 w-8 shrink-0 border p-0.5 bg-[#05080c]"
                    style={{ borderColor: color, boxShadow: `0 0 6px ${color}66` }}
                  >
                    <PixelAvatar agentId={evt.agent_id as AgentId} color={color} />
                  </div>
                  <div className="flex-1 min-w-0">
                    <div className="flex flex-wrap items-center justify-between gap-1 mb-1">
                      <span className="text-[0.68rem] font-bold text-zinc-200 capitalize pixel-font">
                        {evt.agent_id.replace("_", " ")}
                      </span>
                      <div className="flex items-center gap-1.5">
                        <span
                          className={cn(
                            "border px-1.5 py-0.2 text-[0.52rem] font-bold uppercase tracking-wider pixel-font",
                            badge.bg
                          )}
                        >
                          {badge.label}
                        </span>
                        <span className="text-[0.58rem] text-zinc-500 pixel-font">
                          {timeStr}
                        </span>
                      </div>
                    </div>
                    <p className="text-xs text-zinc-300 leading-snug break-words pixel-font">
                      {evt.message}
                    </p>
                    {evt.speech_bubble && (
                      <p className="mt-1 text-[0.62rem] text-[#00ff66] pixel-font font-bold">
                        &ldquo;{evt.speech_bubble}&rdquo;
                      </p>
                    )}
                  </div>
                </div>
              </div>
            );
          })
        )}
      </div>
    </div>
  );
}
