"use client";

import React, { useState, useEffect } from "react";
import { cn } from "@/lib/cn";
import { PixelAvatar, AgentId } from "./PixelCharacter";
import { AgentDisplayState } from "./PixelOfficeCanvas";

interface SystemRosterProps {
  agents: AgentDisplayState[];
  selectedAgentId: AgentId | null;
  onSelectAgent: (agentId: AgentId) => void;
  className?: string;
}

export function SystemRoster({
  agents,
  selectedAgentId,
  onSelectAgent,
  className,
}: SystemRosterProps) {
  const [ticker, setTicker] = useState<number>(0);

  useEffect(() => {
    const timer = setInterval(() => {
      setTicker((t) => t + 1);
    }, 1000);
    return () => clearInterval(timer);
  }, []);

  // Format seconds as MM:SS
  const formatTimer = (offsetSeconds: number) => {
    const total = ticker + offsetSeconds;
    const mins = Math.floor((total % 3600) / 60);
    const secs = total % 60;
    return `${mins.toString().padStart(2, "0")}:${secs.toString().padStart(2, "0")}`;
  };

  const getRosterData = (agent: AgentDisplayState, index: number) => {
    const isMain = agent.id === "negotiation";
    const status = agent.state.status || "idle";

    let cmd = "CMD > IDLING...";
    let tok = "0 tok";
    let cost = "₹0.00";
    let progressPct = 25;
    let progressColor = "#3b82f6";

    switch (agent.id) {
      case "negotiation":
        cmd = status === "working" ? "CMD > EVALUATING BUYER OFFER & STRATEGY..." : "CMD > AWAITING INCOMING OFFERS...";
        tok = "840K tok";
        cost = "₹142.50";
        progressPct = 80;
        progressColor = "#3b82f6";
        break;
      case "pricing":
        cmd = status === "investigating" || status === "working" ? "CMD > CALCULATING MARGINS & FLOOR BOUNDS..." : "CMD > VERIFYING VOLUME TIERS...";
        tok = "620K tok";
        cost = "₹95.20";
        progressPct = 85;
        progressColor = "#10b981";
        break;
      case "inventory":
        cmd = status === "investigating" || status === "working" ? "CMD > VERIFYING STOCK & RESERVATIONS..." : "CMD > MONITORING WAREHOUSE STOCK...";
        tok = "410K tok";
        cost = "₹62.10";
        progressPct = 60;
        progressColor = "#f59e0b";
        break;
      case "security":
        cmd = status === "investigating" || status === "working" ? "CMD > SCANNING PROMPT INJECTION & POLICY..." : "CMD > POLICY SHIELD ACTIVE...";
        tok = "530K tok";
        cost = "₹78.40";
        progressPct = 95;
        progressColor = "#ef4444";
        break;
      case "analytics":
        cmd = status === "working" ? "CMD > TRACKING CONVERSIONS & PROFIT..." : "CMD > METRICS & OUTCOMES READY...";
        tok = "310K tok";
        cost = "₹45.00";
        progressPct = 50;
        progressColor = "#8b5cf6";
        break;
    }

    return { isMain, cmd, tok, cost, progressPct, progressColor, timerOffset: index * 47 };
  };

  return (
    <div
      className={cn(
        "flex flex-col border border-slate-700/80 bg-slate-900 p-4 shadow-md rounded-lg select-none",
        className
      )}
    >
      {/* Header */}
      <div className="flex items-center justify-between border-b border-zinc-800 pb-3 mb-3">
        <div className="flex items-center gap-2">
          <h2 className="text-xs font-semibold uppercase tracking-wider text-slate-100">
            System Roster
          </h2>
        </div>
        <span className="border border-zinc-700 bg-zinc-800 px-1.5 py-0.5 text-[0.6rem] text-zinc-300 rounded">
          {agents.length} AGENTS ACTIVE
        </span>
      </div>

      {/* Agents Roster List */}
      <div className="space-y-2.5 overflow-y-auto max-h-[580px] pr-1">
        {agents.map((agent, idx) => {
          const { isMain, cmd, tok, cost, progressPct, progressColor } = getRosterData(agent, idx);
          const isSelected = selectedAgentId === agent.id;
          const status = agent.state.status || "idle";

          return (
            <div
              key={agent.id}
              onClick={() => onSelectAgent(agent.id)}
              className={cn(
                "border p-3 transition-colors cursor-pointer rounded-md bg-slate-950/70",
                isSelected
                  ? "border-blue-500 bg-blue-950/20"
                  : "border-slate-800 hover:border-slate-700 hover:bg-slate-800/40"
              )}
            >
              {/* Agent Handle Header */}
              <div className="flex items-center justify-between mb-1 text-[0.68rem]">
                <div className="flex items-center gap-2">
                  <span className="font-semibold text-slate-100">
                    pixel-{agent.id}-desk
                  </span>
                  {isMain && (
                    <span className="border border-blue-500/40 bg-blue-500/10 px-1 py-0.2 text-[0.55rem] font-medium text-blue-400 rounded">
                      LEAD
                    </span>
                  )}
                </div>
                <span
                  className={cn(
                    "px-1.5 py-0.2 text-[0.55rem] font-medium uppercase border rounded",
                    status === "working"
                      ? "border-blue-500/40 bg-blue-500/10 text-blue-400"
                      : status === "investigating"
                      ? "border-indigo-500/40 bg-indigo-500/10 text-indigo-400"
                      : status === "waiting_approval"
                      ? "border-amber-500/40 bg-amber-500/10 text-amber-400"
                      : "border-zinc-700 bg-zinc-800 text-zinc-400"
                  )}
                >
                  {status === "working" ? "ACTIVE" : status === "investigating" ? "ANALYZING" : status === "waiting_approval" ? "WAITING" : "IDLE"}
                </span>
              </div>

              {/* Command line */}
              <div className="text-[0.62rem] text-zinc-400 font-mono mb-2 truncate">
                {agent.state.speech_bubble ? `CMD > ${agent.state.speech_bubble}` : cmd}
              </div>

              {/* Progress Bar */}
              <div className="h-1.5 w-full bg-slate-900 border border-slate-800 mb-2 overflow-hidden rounded">
                <div
                  className="h-full transition-all duration-500 rounded"
                  style={{
                    width: `${progressPct}%`,
                    backgroundColor: progressColor,
                  }}
                />
              </div>

              {/* Metrics Row */}
              <div className="flex items-center justify-between text-[0.6rem] text-zinc-400">
                <span>TX: <strong className="text-zinc-200">{tok}</strong></span>
                <span className="text-zinc-200 font-medium">{cost}</span>
                <span className="text-zinc-400">load {progressPct}%</span>
              </div>
            </div>
          );
        })}
      </div>

      {/* Miniature Avatar Dock at Bottom */}
      <div className="mt-4 border-t border-zinc-800 pt-3">
        <div className="flex items-center justify-between gap-1 overflow-x-auto pb-1">
          {agents.map((agent, idx) => {
            const { timerOffset } = getRosterData(agent, idx);
            const isSelected = selectedAgentId === agent.id;
            const status = agent.state.status || "idle";

            return (
              <button
                key={agent.id}
                onClick={() => onSelectAgent(agent.id)}
                className={cn(
                  "flex flex-col items-center border p-1 min-w-[54px] transition-colors rounded-md bg-slate-950/70",
                  isSelected
                    ? "border-blue-500 bg-blue-950/30"
                    : "border-slate-800 hover:border-slate-700"
                )}
              >
                {/* Mini badge */}
                <span className="text-[0.45rem] font-semibold text-zinc-400 uppercase truncate max-w-[50px]">
                  {agent.id.slice(0, 5)}
                </span>
                {/* Mini avatar */}
                <div className="h-7 w-7 my-0.5">
                  <PixelAvatar agentId={agent.id} color={agent.color} />
                </div>
                {/* Status indicator */}
                <span
                  className={cn(
                    "text-[0.45rem] font-medium truncate px-0.5",
                    status === "working" ? "text-blue-400" : "text-zinc-500"
                  )}
                >
                  {status === "working" ? "Active" : "Idling"}
                </span>
                {/* Timer */}
                <span className="text-[0.48rem] text-zinc-400 font-mono">
                  {formatTimer(timerOffset)}
                </span>
              </button>
            );
          })}
        </div>

        <div className="mt-2 flex items-center justify-between text-[0.6rem] text-zinc-400">
          <span>DESK FOCUS</span>
          <span className="text-blue-400 font-medium">
            ACTIVE: {selectedAgentId ? selectedAgentId.toUpperCase() : "NONE"}
          </span>
        </div>
      </div>
    </div>
  );
}
