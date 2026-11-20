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
        return { label: "WORKING", color: "border-[#00ff66] bg-[#00ff66]/20 text-[#00ff66]" };
      case "investigating":
        return { label: "INVESTIGATING", color: "border-[#00f0ff] bg-[#00f0ff]/20 text-[#00f0ff]" };
      case "communicating":
        return { label: "COMMUNICATING", color: "border-[#a855f7] bg-[#a855f7]/20 text-[#a855f7]" };
      case "waiting_approval":
        return { label: "WAITING APPROVAL", color: "border-[#ffe600] bg-[#ffe600]/20 text-[#ffe600]" };
      case "escalated":
        return { label: "ESCALATED", color: "border-[#ff0055] bg-[#ff0055]/20 text-[#ff0055]" };
      case "completed":
        return { label: "COMPLETED", color: "border-[#00ff66] bg-[#00ff66]/20 text-[#00ff66]" };
      case "error":
        return { label: "ERROR", color: "border-[#ff0055] bg-[#ff0055]/20 text-[#ff0055]" };
      default:
        return { label: "IDLE", color: "border-zinc-700 bg-zinc-900 text-zinc-400" };
    }
  };

  const badge = getStatusBadge();

  return (
    <div className="border-2 border-[#00f0ff] bg-[#070d14] p-5 shadow-[4px_4px_0px_#000000,0_0_15px_rgba(0,240,255,0.15)] select-none">
      {/* Header */}
      <div className="flex items-start justify-between border-b-2 border-zinc-800 pb-3">
        <div className="flex items-center gap-3">
          <div
            className="h-12 w-12 border-2 p-1 bg-[#090f18] shadow-[2px_2px_0px_#000]"
            style={{ borderColor: agent.color }}
          >
            <PixelAvatar agentId={agent.id} color={agent.color} />
          </div>
          <div>
            <div className="flex items-center gap-2">
              <h3 className="font-bold text-base text-[#e6f8f0] pixel-font">{agent.name}</h3>
              <span
                className={cn(
                  "border px-1.5 py-0.2 text-[0.55rem] font-bold uppercase tracking-wider pixel-font",
                  badge.color
                )}
              >
                {badge.label}
              </span>
            </div>
            <p className="text-[0.68rem] text-zinc-400 pixel-font mt-0.5">{agent.role_title} • {agent.department}</p>
          </div>
        </div>
        <button
          onClick={onClose}
          className="border border-zinc-700 bg-zinc-900 px-2 py-1 text-xs text-zinc-400 hover:border-[#ff0055] hover:text-[#ff0055] pixel-font font-bold"
          aria-label="Close details"
        >
          ✕
        </button>
      </div>

      {/* Description & Speech */}
      <div className="mt-4 space-y-3">
        <p className="text-xs leading-relaxed text-zinc-300 pixel-font">
          {agent.description}
        </p>

        {agent.state.speech_bubble && (
          <div className="border-2 border-[#00ff66] bg-[#06120e] p-2.5 shadow-[2px_2px_0px_#000]">
            <span className="text-[0.6rem] font-bold uppercase text-[#00ff66] pixel-font block">
              OBSERVATION / SPEECH:
            </span>
            <p className="mt-1 text-xs text-[#00ff66] pixel-font font-bold">
              &ldquo;{agent.state.speech_bubble}&rdquo;
            </p>
          </div>
        )}
      </div>

      {/* Authority & Policy Limits */}
      <div className="mt-4 grid grid-cols-2 gap-2 text-xs">
        <div className="border border-zinc-800 bg-[#090f18] p-2.5 shadow-[2px_2px_0px_#000]">
          <span className="text-[0.6rem] text-zinc-500 uppercase pixel-font block">
            AUTONOMOUS LIMIT
          </span>
          <span className="font-bold text-[#00ff66] pixel-font">
            {isAutonomous ? `₹${limitRupees}` : "Zero (Requires Review)"}
          </span>
        </div>
        <div className="border border-zinc-800 bg-[#090f18] p-2.5 shadow-[2px_2px_0px_#000]">
          <span className="text-[0.6rem] text-zinc-500 uppercase pixel-font block">
            DESK LOCATION
          </span>
          <span className="font-bold text-[#00f0ff] pixel-font">
            X:{agent.desk_coordinates[0]}, Y:{agent.desk_coordinates[1]}
          </span>
        </div>
      </div>

      {/* Capabilities */}
      <div className="mt-4">
        <span className="text-[0.6rem] font-bold uppercase text-zinc-500 pixel-font block mb-1.5">
          SPECIALIZED CAPABILITIES:
        </span>
        <div className="flex flex-wrap gap-1.5">
          {agent.capabilities.map((cap) => (
            <span
              key={cap}
              className="border border-zinc-800 bg-zinc-900 px-2 py-0.5 text-[0.62rem] text-zinc-300 pixel-font"
            >
              {cap.replace(/_/g, " ")}
            </span>
          ))}
        </div>
      </div>

      {/* Action Buttons */}
      <div className="mt-5 flex flex-wrap gap-2 pt-3 border-t-2 border-zinc-800">
        <Link
          href={`/chat?agent=${agent.id}`}
          className="flex-1 border-2 border-[#00ff66] bg-[#00ff66] px-3 py-1.5 text-center text-xs font-bold text-black shadow-[2px_2px_0px_#000] hover:bg-[#33ff88] pixel-font transition-all"
        >
          Chat with {agent.name.split(" ")[0]}
        </Link>
        <Link
          href={`/tasks?agent=${agent.id}`}
          className="border-2 border-zinc-700 bg-zinc-900 px-3 py-1.5 text-xs font-bold text-zinc-200 hover:border-[#00f0ff] hover:text-[#00f0ff] shadow-[2px_2px_0px_#000] pixel-font transition-all"
        >
          View Tasks
        </Link>
      </div>
    </div>
  );
}
