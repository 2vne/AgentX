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
    const isMain = agent.id === "finance" || agent.id === "human_manager";
    const status = agent.state.status || "idle";

    let cmd = "CMD > IDLING...";
    let tok = "0 tok";
    let cost = "$0.0000";
    let progressPct = 15;
    let progressColor = "#00ff66";

    switch (agent.id) {
      case "finance":
        cmd = status === "working" ? "CMD > FORECASTING CASHFLOW & LEDGER..." : "CMD > VERIFYING CITATIONS...";
        tok = "1.2M tok";
        cost = "$0.7813";
        progressPct = 82;
        progressColor = "#00ff66";
        break;
      case "risk":
        cmd = status === "waiting_approval" ? "CMD > WAITING HUMAN APPROVAL..." : "CMD > ANOMALY RADAR SCANNING...";
        tok = "840K tok";
        cost = "$0.4120";
        progressPct = 65;
        progressColor = "#ff0055";
        break;
      case "operations":
        cmd = status === "working" ? "CMD > EXECUTING REFUND BATCH..." : "CMD > LEDGER MUTATION READY...";
        tok = "520K tok";
        cost = "$0.2980";
        progressPct = 48;
        progressColor = "#a855f7";
        break;
      case "support":
        cmd = "CMD > MONITORING CUSTOMER DISPUTES...";
        tok = "310K tok";
        cost = "$0.1420";
        progressPct = 32;
        progressColor = "#00f0ff";
        break;
      case "sales":
        cmd = "CMD > AUDITING RECURRING MANDATES...";
        tok = "460K tok";
        cost = "$0.2150";
        progressPct = 54;
        progressColor = "#ffe600";
        break;
      case "human_manager":
        cmd = "CMD > POLICY GOVERNANCE & APPROVALS...";
        tok = "95K tok";
        cost = "$0.0650";
        progressPct = 90;
        progressColor = "#ff007f";
        break;
    }

    return { isMain, cmd, tok, cost, progressPct, progressColor, timerOffset: index * 47 };
  };

  return (
    <div
      className={cn(
        "flex flex-col border-2 border-[#00f0ff] bg-[#070b12] p-4 shadow-[4px_4px_0px_#000000,0_0_15px_rgba(0,240,255,0.15)] select-none",
        className
      )}
    >
      {/* Header */}
      <div className="flex items-center justify-between border-b-2 border-zinc-800 pb-3 mb-3">
        <div className="flex items-center gap-2">
          <span className="text-base text-[#00ff66]">▦</span>
          <h2 className="pixel-font text-xs font-bold uppercase tracking-wider text-[#00ff66]">
            System Roster
          </h2>
        </div>
        <span className="border border-zinc-700 bg-zinc-900 px-1.5 py-0.5 text-[0.6rem] pixel-font text-zinc-400">
          {agents.length} AGENTS ONLINE
        </span>
      </div>

      {/* Agents Roster List (Matching reference image) */}
      <div className="space-y-3 overflow-y-auto max-h-[580px] pr-1">
        {agents.map((agent, idx) => {
          const { isMain, cmd, tok, cost, progressPct, progressColor } = getRosterData(agent, idx);
          const isSelected = selectedAgentId === agent.id;
          const status = agent.state.status || "idle";

          return (
            <div
              key={agent.id}
              onClick={() => onSelectAgent(agent.id)}
              className={cn(
                "border-2 p-3 transition-all cursor-pointer bg-[#0a1018]",
                isSelected
                  ? "border-[#00ff66] bg-[#00ff66]/10 shadow-[0_0_10px_rgba(0,255,102,0.3)]"
                  : "border-zinc-800 hover:border-[#00f0ff] hover:bg-[#00f0ff]/5"
              )}
            >
              {/* Agent Handle Header */}
              <div className="flex items-center justify-between mb-1 text-[0.68rem] pixel-font">
                <div className="flex items-center gap-2">
                  <span className="font-bold text-[#e6f8f0]">
                    pixel-{agent.id}-desk
                  </span>
                  {isMain && (
                    <span className="border border-blue-500 bg-blue-950 px-1 py-0.2 text-[0.55rem] font-bold text-blue-300">
                      MAIN
                    </span>
                  )}
                </div>
                <span
                  className={cn(
                    "px-1.5 py-0.2 text-[0.55rem] font-bold uppercase border",
                    status === "working"
                      ? "border-[#00ff66] bg-[#00ff66]/20 text-[#00ff66]"
                      : status === "waiting_approval"
                      ? "border-[#ffe600] bg-[#ffe600]/20 text-[#ffe600]"
                      : "border-zinc-700 bg-zinc-900 text-zinc-400"
                  )}
                >
                  {status === "working" ? "THINKING" : status === "waiting_approval" ? "WAITING" : "IDLE"}
                </span>
              </div>

              {/* Command line */}
              <div className="text-[0.62rem] text-zinc-400 font-mono mb-2 truncate">
                {agent.state.speech_bubble ? `CMD > ${agent.state.speech_bubble}` : cmd}
              </div>

              {/* Animated Progress Bar */}
              <div className="h-1.5 w-full bg-zinc-900 border border-zinc-800 mb-2 overflow-hidden">
                <div
                  className="h-full transition-all duration-500 animate-neon-stripe"
                  style={{
                    width: `${progressPct}%`,
                    backgroundColor: progressColor,
                    boxShadow: `0 0 8px ${progressColor}`,
                  }}
                />
              </div>

              {/* Metrics Row */}
              <div className="flex items-center justify-between text-[0.6rem] pixel-font text-zinc-500">
                <span>TX: <strong className="text-zinc-300">{tok}</strong></span>
                <span className="text-zinc-300 font-bold">{cost}</span>
                <span className="text-zinc-400">~ctx {progressPct}%</span>
              </div>
            </div>
          );
        })}
      </div>

      {/* Miniature Avatar Dock at Bottom (Matching reference footer) */}
      <div className="mt-4 border-t-2 border-zinc-800 pt-3">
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
                  "flex flex-col items-center border p-1 min-w-[52px] transition-all bg-[#0a0f16]",
                  isSelected
                    ? "border-[#00ff66] bg-[#00ff66]/15 shadow-[0_0_8px_#00ff66]"
                    : "border-zinc-800 hover:border-[#00f0ff]"
                )}
              >
                {/* Mini badge */}
                <span className="text-[0.45rem] font-bold text-zinc-400 uppercase pixel-font truncate max-w-[50px]">
                  {agent.id.slice(0, 5)}
                </span>
                {/* Mini avatar */}
                <div className="h-7 w-7 my-0.5">
                  <PixelAvatar agentId={agent.id} color={agent.color} />
                </div>
                {/* Status indicator */}
                <span
                  className={cn(
                    "text-[0.45rem] font-bold pixel-font truncate px-0.5",
                    status === "working" ? "text-[#00ff66]" : "text-zinc-500"
                  )}
                >
                  {status === "working" ? "Thinking" : "Idling"}
                </span>
                {/* Timer */}
                <span className="text-[0.48rem] text-zinc-400 font-mono">
                  {formatTimer(timerOffset)}
                </span>
              </button>
            );
          })}
        </div>

        <div className="mt-2 flex items-center justify-between text-[0.6rem] pixel-font text-zinc-500">
          <span>DESK FOCUS</span>
          <span className="text-[#00f0ff]">
            ACTIVE: {selectedAgentId ? selectedAgentId.toUpperCase() : "NONE"}
          </span>
        </div>
      </div>
    </div>
  );
}
