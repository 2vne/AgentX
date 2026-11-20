"use client";

import React from "react";
import { cn } from "@/lib/cn";

export type AgentId = "finance" | "support" | "operations" | "sales" | "risk" | "human_manager";

export type AgentStatus =
  | "idle"
  | "thinking"
  | "working"
  | "investigating"
  | "communicating"
  | "waiting_approval"
  | "escalated"
  | "completed"
  | "error";

interface PixelCharacterProps {
  agentId: AgentId;
  status: AgentStatus;
  speechBubble?: string | null;
  name: string;
  role: string;
  color: string;
  onClick?: () => void;
  className?: string;
  isDetailed?: boolean;
}

// Pixel art SVG avatars with distinct retro clothing and accessories
export function PixelAvatar({ agentId }: { agentId: AgentId; color?: string }) {
  switch (agentId) {
    case "finance":
      // Finance: Blue shirt, glasses, ledger tablet
      return (
        <svg viewBox="0 0 32 32" className="h-full w-full pixel-art" shapeRendering="crispEdges">
          {/* Hair */}
          <rect x="10" y="4" width="12" height="4" fill="#3b2b1a" />
          <rect x="8" y="6" width="16" height="4" fill="#3b2b1a" />
          {/* Face */}
          <rect x="10" y="8" width="12" height="8" fill="#fcd3a1" />
          {/* Glasses */}
          <rect x="11" y="10" width="4" height="3" fill="#1e3a8a" />
          <rect x="17" y="10" width="4" height="3" fill="#1e3a8a" />
          <rect x="15" y="11" width="2" height="1" fill="#1e3a8a" />
          <rect x="12" y="11" width="2" height="1" fill="#93c5fd" />
          <rect x="18" y="11" width="2" height="1" fill="#93c5fd" />
          {/* Mouth */}
          <rect x="14" y="14" width="4" height="1" fill="#9f1239" />
          {/* Tie & Collar */}
          <rect x="14" y="16" width="4" height="2" fill="#ffffff" />
          <rect x="15" y="17" width="2" height="5" fill="#1d4ed8" />
          {/* Suit Body */}
          <rect x="8" y="16" width="16" height="10" fill="#1e3a8a" />
          <rect x="6" y="18" width="4" height="7" fill="#1e3a8a" />
          <rect x="22" y="18" width="4" height="7" fill="#1e3a8a" />
          {/* Hands */}
          <rect x="6" y="24" width="3" height="3" fill="#fcd3a1" />
          <rect x="23" y="24" width="3" height="3" fill="#fcd3a1" />
          {/* Pants */}
          <rect x="10" y="26" width="5" height="5" fill="#172554" />
          <rect x="17" y="26" width="5" height="5" fill="#172554" />
          {/* Shoes */}
          <rect x="9" y="30" width="6" height="2" fill="#0f172a" />
          <rect x="17" y="30" width="6" height="2" fill="#0f172a" />
        </svg>
      );

    case "support":
      // Support: Emerald outfit, headset, mic
      return (
        <svg viewBox="0 0 32 32" className="h-full w-full pixel-art" shapeRendering="crispEdges">
          {/* Hair */}
          <rect x="10" y="4" width="12" height="5" fill="#78350f" />
          <rect x="8" y="7" width="16" height="6" fill="#78350f" />
          {/* Headset Band */}
          <rect x="9" y="5" width="14" height="2" fill="#334155" />
          <rect x="8" y="7" width="3" height="4" fill="#0f172a" />
          <rect x="21" y="7" width="3" height="4" fill="#0f172a" />
          {/* Mic */}
          <rect x="22" y="11" width="1" height="4" fill="#334155" />
          <rect x="18" y="14" width="4" height="2" fill="#047857" />
          {/* Face */}
          <rect x="11" y="8" width="10" height="7" fill="#fed7aa" />
          {/* Eyes */}
          <rect x="13" y="10" width="2" height="2" fill="#1e293b" />
          <rect x="17" y="10" width="2" height="2" fill="#1e293b" />
          {/* Smile */}
          <rect x="14" y="13" width="4" height="1" fill="#e11d48" />
          {/* Body */}
          <rect x="9" y="16" width="14" height="9" fill="#059669" />
          <rect x="7" y="17" width="3" height="7" fill="#047857" />
          <rect x="22" y="17" width="3" height="7" fill="#047857" />
          {/* Hands */}
          <rect x="7" y="24" width="3" height="2" fill="#fed7aa" />
          <rect x="22" y="24" width="3" height="2" fill="#fed7aa" />
          {/* Pants */}
          <rect x="10" y="25" width="5" height="5" fill="#064e3b" />
          <rect x="17" y="25" width="5" height="5" fill="#064e3b" />
          {/* Shoes */}
          <rect x="9" y="30" width="6" height="2" fill="#0f172a" />
          <rect x="17" y="30" width="6" height="2" fill="#0f172a" />
        </svg>
      );

    case "risk":
      // Risk: Dark detective coat, red badge, investigative look
      return (
        <svg viewBox="0 0 32 32" className="h-full w-full pixel-art" shapeRendering="crispEdges">
          {/* Fedora / Hat */}
          <rect x="6" y="5" width="20" height="2" fill="#991b1b" />
          <rect x="9" y="3" width="14" height="3" fill="#dc2626" />
          {/* Hat band */}
          <rect x="9" y="5" width="14" height="1" fill="#0f172a" />
          {/* Face */}
          <rect x="10" y="7" width="12" height="8" fill="#fcd3a1" />
          {/* Keen Eyes */}
          <rect x="12" y="10" width="3" height="1" fill="#0f172a" />
          <rect x="17" y="10" width="3" height="1" fill="#0f172a" />
          {/* Serious mouth */}
          <rect x="14" y="13" width="4" height="1" fill="#7f1d1d" />
          {/* Trench Coat */}
          <rect x="8" y="15" width="16" height="11" fill="#991b1b" />
          <rect x="14" y="15" width="4" height="11" fill="#7f1d1d" />
          <rect x="6" y="16" width="3" height="8" fill="#b91c1c" />
          <rect x="23" y="16" width="3" height="8" fill="#b91c1c" />
          {/* Shield Badge */}
          <rect x="10" y="17" width="3" height="3" fill="#fbbf24" />
          {/* Magnifying Glass in hand */}
          <rect x="23" y="21" width="3" height="3" fill="#fcd3a1" />
          <circle cx="26" cy="24" r="2" fill="#67e8f9" />
          {/* Pants */}
          <rect x="10" y="26" width="5" height="4" fill="#450a0a" />
          <rect x="17" y="26" width="5" height="4" fill="#450a0a" />
          {/* Shoes */}
          <rect x="9" y="30" width="6" height="2" fill="#0f172a" />
          <rect x="17" y="30" width="6" height="2" fill="#0f172a" />
        </svg>
      );

    case "operations":
      // Operations: Purple vest, technical tools, execution wrench
      return (
        <svg viewBox="0 0 32 32" className="h-full w-full pixel-art" shapeRendering="crispEdges">
          {/* Cap */}
          <rect x="8" y="4" width="16" height="4" fill="#6d28d9" />
          <rect x="18" y="5" width="7" height="2" fill="#4c1d95" />
          {/* Face */}
          <rect x="10" y="8" width="12" height="7" fill="#fed7aa" />
          {/* Focused eyes */}
          <rect x="12" y="10" width="2" height="2" fill="#312e81" />
          <rect x="18" y="10" width="2" height="2" fill="#312e81" />
          {/* Mouth */}
          <rect x="14" y="13" width="4" height="1" fill="#581c87" />
          {/* Work Jumpsuit */}
          <rect x="8" y="15" width="16" height="11" fill="#7c3aed" />
          <rect x="13" y="15" width="6" height="11" fill="#6d28d9" />
          {/* Tool belt */}
          <rect x="8" y="21" width="16" height="2" fill="#f59e0b" />
          <rect x="11" y="22" width="2" height="3" fill="#94a3b8" />
          <rect x="19" y="22" width="2" height="3" fill="#94a3b8" />
          {/* Pants */}
          <rect x="10" y="26" width="5" height="4" fill="#4c1d95" />
          <rect x="17" y="26" width="5" height="4" fill="#4c1d95" />
          {/* Heavy Boots */}
          <rect x="9" y="30" width="6" height="2" fill="#78350f" />
          <rect x="17" y="30" width="6" height="2" fill="#78350f" />
        </svg>
      );

    case "sales":
      // Sales: Amber blazer, charming tie, briefing folder
      return (
        <svg viewBox="0 0 32 32" className="h-full w-full pixel-art" shapeRendering="crispEdges">
          {/* Sleek Hair */}
          <rect x="9" y="3" width="14" height="5" fill="#18181b" />
          {/* Face */}
          <rect x="10" y="8" width="12" height="7" fill="#fcd3a1" />
          {/* Expressive eyes */}
          <rect x="12" y="10" width="2" height="2" fill="#09090b" />
          <rect x="18" y="10" width="2" height="2" fill="#09090b" />
          {/* Big smile */}
          <rect x="13" y="13" width="6" height="1" fill="#dc2626" />
          {/* Blazer */}
          <rect x="8" y="15" width="16" height="10" fill="#d97706" />
          <rect x="13" y="15" width="6" height="3" fill="#ffffff" />
          <rect x="15" y="17" width="2" height="6" fill="#b45309" />
          {/* Briefcase in hand */}
          <rect x="4" y="21" width="4" height="6" fill="#78350f" />
          <rect x="5" y="20" width="2" height="1" fill="#d97706" />
          {/* Pants */}
          <rect x="10" y="25" width="5" height="5" fill="#451a03" />
          <rect x="17" y="25" width="5" height="5" fill="#451a03" />
          {/* Polished Shoes */}
          <rect x="9" y="30" width="6" height="2" fill="#0f172a" />
          <rect x="17" y="30" width="6" height="2" fill="#0f172a" />
        </svg>
      );

    case "human_manager":
      // Manager: Executive dark magenta suit, gold watch, authority crown/star
      return (
        <svg viewBox="0 0 32 32" className="h-full w-full pixel-art" shapeRendering="crispEdges">
          {/* Hair & Golden Pin */}
          <rect x="9" y="3" width="14" height="5" fill="#451a03" />
          <rect x="15" y="2" width="2" height="2" fill="#eab308" />
          {/* Face */}
          <rect x="10" y="8" width="12" height="7" fill="#fed7aa" />
          {/* Authoritative eyes */}
          <rect x="12" y="10" width="2" height="2" fill="#4c0519" />
          <rect x="18" y="10" width="2" height="2" fill="#4c0519" />
          {/* Confident Smile */}
          <rect x="14" y="13" width="4" height="1" fill="#be123c" />
          {/* Executive Suit */}
          <rect x="8" y="15" width="16" height="11" fill="#be185d" />
          <rect x="13" y="15" width="6" height="4" fill="#fdf2f8" />
          {/* Gold necklace/tie */}
          <rect x="15" y="17" width="2" height="4" fill="#eab308" />
          {/* Gold Watch on wrist */}
          <rect x="7" y="23" width="2" height="2" fill="#eab308" />
          {/* Pants */}
          <rect x="10" y="26" width="5" height="4" fill="#500724" />
          <rect x="17" y="26" width="5" height="4" fill="#500724" />
          {/* Shoes */}
          <rect x="9" y="30" width="6" height="2" fill="#18181b" />
          <rect x="17" y="30" width="6" height="2" fill="#18181b" />
        </svg>
      );
  }
}

export function PixelCharacter({
  agentId,
  status,
  speechBubble,
  name,
  role,
  color,
  onClick,
  className,
  isDetailed = false,
}: PixelCharacterProps) {
  const getStatusBadge = () => {
    switch (status) {
      case "working":
        return { label: "TYPING", color: "bg-blue-500 text-white animate-pulse" };
      case "investigating":
        return { label: "ANALYZING", color: "bg-indigo-500 text-white animate-pulse" };
      case "communicating":
        return { label: "TALKING", color: "bg-purple-500 text-white" };
      case "waiting_approval":
        return { label: "WAITING", color: "bg-amber-500 text-black font-bold animate-bounce" };
      case "escalated":
        return { label: "ALERT", color: "bg-red-600 text-white font-bold animate-ping" };
      case "completed":
        return { label: "DONE", color: "bg-emerald-500 text-white" };
      case "error":
        return { label: "ERROR", color: "bg-rose-600 text-white" };
      default:
        return { label: "IDLE", color: "bg-zinc-600 text-zinc-200" };
    }
  };

  const badge = getStatusBadge();

  return (
    <div
      onClick={onClick}
      className={cn(
        "group relative flex flex-col items-center cursor-pointer select-none transition-transform hover:scale-110",
        status === "working" && "animate-pixel-bounce",
        status === "communicating" && "translate-x-1",
        className
      )}
    >
      {/* Speech Bubble - RPG Dialog Box */}
      {speechBubble ? (
        <div className="absolute -top-12 z-30 min-w-[120px] max-w-[200px] whitespace-normal border-2 border-[#00f0ff] bg-[#060b12] px-2 py-1 text-center shadow-[3px_3px_0px_#000000]">
          <p className="pixel-font text-[0.62rem] font-bold leading-tight text-[#00ff66]">
            {speechBubble}
          </p>
          {/* Pixelated Tail */}
          <div className="absolute left-1/2 -bottom-[5px] -translate-x-1/2 w-2 h-1 bg-[#00f0ff]" />
          <div className="absolute left-1/2 -bottom-[3px] -translate-x-1/2 w-1 h-1 bg-[#060b12]" />
        </div>
      ) : null}

      {/* Status indicator badge */}
      <span
        className={cn(
          "mb-1 px-1.5 py-0.5 text-[0.52rem] font-bold uppercase tracking-wider pixel-font border shadow-[1px_1px_0px_#000000]",
          badge.color
        )}
      >
        {badge.label}
      </span>

      {/* Avatar Container */}
      <div
        className={cn(
          "relative h-13 w-13 p-1 transition-all border-2 bg-[#090f18] shadow-[3px_3px_0px_#000000]"
        )}
        style={{
          borderColor: color,
          boxShadow: `0 0 10px ${color}66, 3px 3px 0px #000000`
        }}
      >
        <PixelAvatar agentId={agentId} color={color} />

        {/* Working animation indicator */}
        {status === "working" && (
          <div className="absolute -right-1 -top-1 flex gap-0.5 bg-[#00f0ff] px-1 py-0.5 border border-black shadow">
            <span className="h-1.5 w-1.5 bg-black animate-[typing-indicator_0.8s_infinite]" />
            <span className="h-1.5 w-1.5 bg-black animate-[typing-indicator_0.8s_infinite_0.2s]" />
          </div>
        )}

        {/* Waiting approval icon */}
        {status === "waiting_approval" && (
          <span className="absolute -right-2 -top-2 flex h-4 w-4 items-center justify-center border border-black bg-[#ffe600] text-[0.55rem] font-bold text-black shadow">
            !
          </span>
        )}
      </div>

      {/* Character Label */}
      <div className="mt-1 flex flex-col items-center text-center">
        <span className="text-[0.68rem] font-bold text-[#e6f8f0] pixel-font">
          {name}
        </span>
        {isDetailed && (
          <span className="text-[0.55rem] text-[#8ba89b] pixel-font">
            {role}
          </span>
        )}
      </div>
    </div>
  );
}
