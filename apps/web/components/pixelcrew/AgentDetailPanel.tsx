"use client";

import React from "react";
import Link from "next/link";
import { cn } from "@/lib/cn";
import { PixelAvatar } from "./PixelCharacter";
import { AgentDisplayState } from "./PixelOfficeCanvas";

interface AgentDetailPanelProps {
  agent: AgentDisplayState | null;
  onClose: () => void;
}

export function AgentDetailPanel({ agent, onClose }: AgentDetailPanelProps) {
  if (!agent) return null;

  const isAutonomous = agent.autonomous_limit_paise > 0;
  const limitRupees = (agent.autonomous_limit_paise / 100).toLocaleString("en-IN");

  const getStatusBadge = () => {
    switch (agent.state.status) {
      case "working":
        return { label: "ACTIVE", color: "border-blue-500/40 bg-blue-500/10 text-blue-400" };
      case "investigating":
        return { label: "ANALYZING", color: "border-indigo-500/40 bg-indigo-500/10 text-indigo-400" };
      case "communicating":
        return { label: "OFFERING", color: "border-purple-500/40 bg-purple-500/10 text-purple-400" };
      case "waiting_approval":
        return { label: "WAITING APPROVAL", color: "border-amber-500/40 bg-amber-500/10 text-amber-400" };
      case "escalated":
        return { label: "ALERT", color: "border-rose-500/40 bg-rose-500/10 text-rose-400" };
      case "completed":
        return { label: "COMPLETED", color: "border-emerald-500/40 bg-emerald-500/10 text-emerald-400" };
      case "error":
        return { label: "ERROR", color: "border-red-500/40 bg-red-500/10 text-red-400" };
      default:
        return { label: "IDLE", color: "border-slate-700 bg-slate-800 text-slate-400" };
    }
  };

  const badge = getStatusBadge();

  return (
    <div className="border border-slate-700/80 bg-slate-900 p-5 shadow-md rounded-lg select-none">
      {/* Header */}
      <div className="flex items-start justify-between border-b border-slate-800 pb-3">
        <div className="flex items-center gap-3">
          <div
            className="h-12 w-12 border p-1 rounded bg-slate-950"
            style={{ borderColor: agent.color }}
          >
            <PixelAvatar agentId={agent.id} color={agent.color} />
          </div>
          <div>
            <div className="flex items-center gap-2">
              <h3 className="font-semibold text-base text-slate-100">{agent.name}</h3>
              <span
                className={cn(
                  "border px-1.5 py-0.2 text-[0.55rem] font-medium uppercase tracking-wider rounded",
                  badge.color
                )}
              >
                {badge.label}
              </span>
            </div>
            <p className="text-[0.68rem] text-slate-400 mt-0.5">{agent.role_title} • {agent.department}</p>
          </div>
        </div>
        <button
          onClick={onClose}
          className="border border-slate-700 bg-slate-800 px-2.5 py-1 text-xs text-slate-400 hover:border-slate-500 hover:text-slate-200 rounded font-mono font-medium"
          aria-label="Close details"
        >
          [x]
        </button>
      </div>

      {/* Description & Speech */}
      <div className="mt-4 space-y-3">
        <p className="text-xs leading-relaxed text-slate-300">
          {agent.description}
        </p>

        {agent.state.speech_bubble && (
          <div className="border border-slate-700 bg-slate-950/80 p-2.5 rounded">
            <span className="text-[0.6rem] font-semibold uppercase text-blue-400 block">
              OBSERVATION / SPEECH:
            </span>
            <p className="mt-1 text-xs text-slate-100 font-medium">
              &ldquo;{agent.state.speech_bubble}&rdquo;
            </p>
          </div>
        )}
      </div>

      {/* Authority & Policy Limits */}
      <div className="mt-4 grid grid-cols-2 gap-2 text-xs">
        <div className="border border-slate-800 bg-slate-950/60 p-2.5 rounded">
          <span className="text-[0.6rem] text-slate-400 uppercase block font-medium">
            AUTONOMOUS LIMIT
          </span>
          <span className="font-semibold text-emerald-400">
            {isAutonomous ? `₹${limitRupees}` : "Zero (Policy Guard)"}
          </span>
        </div>
        <div className="border border-slate-800 bg-slate-950/60 p-2.5 rounded">
          <span className="text-[0.6rem] text-slate-400 uppercase block font-medium">
            DESK LOCATION
          </span>
          <span className="font-semibold text-blue-400">
            X:{agent.desk_coordinates[0]}, Y:{agent.desk_coordinates[1]}
          </span>
        </div>
      </div>

      {/* Capabilities */}
      <div className="mt-4">
        <span className="text-[0.6rem] font-semibold uppercase text-slate-400 block mb-1.5">
          SPECIALIZED CAPABILITIES:
        </span>
        <div className="flex flex-wrap gap-1.5">
          {agent.capabilities.map((cap) => (
            <span
              key={cap}
              className="border border-slate-800 bg-slate-800/80 px-2 py-0.5 text-[0.62rem] text-slate-300 rounded"
            >
              {cap.replace(/_/g, " ")}
            </span>
          ))}
        </div>
      </div>

      {/* Action Buttons */}
      <div className="mt-5 flex flex-wrap gap-2 pt-3 border-t border-slate-800">
        <Link
          href={`/chat?agent=${agent.id}`}
          className="flex-1 border border-blue-600 bg-blue-600 px-3 py-1.5 text-center text-xs font-semibold text-white rounded hover:bg-blue-500 transition-colors"
        >
          Chat with {agent.name.split(" ")[0]}
        </Link>
        <Link
          href={`/playground?agent=${agent.id}`}
          className="border border-slate-700 bg-slate-800 px-3 py-1.5 text-xs font-medium text-slate-200 hover:border-slate-600 rounded transition-colors"
        >
          Open Playground
        </Link>
      </div>
    </div>
  );
}
