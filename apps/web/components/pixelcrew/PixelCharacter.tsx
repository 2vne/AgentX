"use client";

import React from "react";
import { cn } from "@/lib/cn";

export type AgentId = "negotiation" | "pricing" | "inventory" | "security" | "analytics";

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

// Pixel art SVG avatars with distinct commercial selling roles & accessories
export function PixelAvatar({ agentId }: { agentId: AgentId; color?: string }) {
  switch (agentId) {
    case "negotiation":
      // Negotiation: Chief Commercial Agent - Crisp navy blue blazer, commercial headset, contract tablet
      return (
        <svg viewBox="0 0 32 32" className="h-full w-full pixel-art" shapeRendering="crispEdges">
          {/* Hair */}
          <rect x="10" y="4" width="12" height="4" fill="#1e293b" />
          <rect x="8" y="6" width="16" height="4" fill="#1e293b" />
          {/* Headset Band */}
          <rect x="9" y="4" width="14" height="2" fill="#475569" />
          <rect x="7" y="6" width="3" height="4" fill="#0f172a" />
          <rect x="22" y="6" width="3" height="4" fill="#0f172a" />
          {/* Face */}
          <rect x="10" y="8" width="12" height="8" fill="#fcd3a1" />
          {/* Eyes */}
          <rect x="12" y="10" width="2" height="2" fill="#0f172a" />
          <rect x="18" y="10" width="2" height="2" fill="#0f172a" />
          {/* Confident Smile */}
          <rect x="14" y="13" width="4" height="1" fill="#991b1b" />
          {/* Shirt & Tie */}
          <rect x="13" y="16" width="6" height="2" fill="#ffffff" />
          <rect x="15" y="17" width="2" height="5" fill="#3b82f6" />
          {/* Navy Suit Body */}
          <rect x="8" y="16" width="16" height="10" fill="#1e3a8a" />
          <rect x="6" y="18" width="4" height="7" fill="#1e3a8a" />
          <rect x="22" y="18" width="4" height="7" fill="#1e3a8a" />
          {/* Commercial Contract in Hand */}
          <rect x="4" y="21" width="4" height="6" fill="#f8fafc" />
          <rect x="5" y="22" width="2" height="1" fill="#3b82f6" />
          <rect x="5" y="24" width="2" height="1" fill="#64748b" />
          {/* Hands */}
          <rect x="23" y="24" width="3" height="3" fill="#fcd3a1" />
          {/* Trousers */}
          <rect x="10" y="26" width="5" height="5" fill="#0f172a" />
          <rect x="17" y="26" width="5" height="5" fill="#0f172a" />
          {/* Formal Shoes */}
          <rect x="9" y="30" width="6" height="2" fill="#020617" />
          <rect x="17" y="30" width="6" height="2" fill="#020617" />
        </svg>
      );

    case "pricing":
      // Pricing: Margin Specialist - Emerald tailored vest, analytical glasses, calculator visor
      return (
        <svg viewBox="0 0 32 32" className="h-full w-full pixel-art" shapeRendering="crispEdges">
          {/* Hair */}
          <rect x="10" y="4" width="12" height="4" fill="#3b2b1a" />
          <rect x="8" y="6" width="16" height="4" fill="#3b2b1a" />
          {/* Face */}
          <rect x="10" y="8" width="12" height="8" fill="#fed7aa" />
          {/* Analytical Glasses / Visor */}
          <rect x="11" y="9" width="4" height="3" fill="#065f46" />
          <rect x="17" y="9" width="4" height="3" fill="#065f46" />
          <rect x="15" y="10" width="2" height="1" fill="#065f46" />
          <rect x="12" y="10" width="2" height="1" fill="#6ee7b7" />
          <rect x="18" y="10" width="2" height="1" fill="#6ee7b7" />
          {/* Mouth */}
          <rect x="14" y="14" width="4" height="1" fill="#047857" />
          {/* White Shirt Collar */}
          <rect x="13" y="16" width="6" height="2" fill="#ffffff" />
          {/* Emerald Vest */}
          <rect x="8" y="16" width="16" height="10" fill="#059669" />
          <rect x="6" y="17" width="3" height="7" fill="#10b981" />
          <rect x="23" y="17" width="3" height="7" fill="#10b981" />
          {/* Pricing Calculator in Hand */}
          <rect x="23" y="21" width="5" height="6" fill="#064e3b" />
          <rect x="24" y="22" width="3" height="2" fill="#a7f3d0" />
          <rect x="24" y="25" width="1" height="1" fill="#fcd34d" />
          <rect x="26" y="25" width="1" height="1" fill="#fcd34d" />
          {/* Hands */}
          <rect x="6" y="24" width="3" height="2" fill="#fed7aa" />
          {/* Pants */}
          <rect x="10" y="26" width="5" height="5" fill="#064e3b" />
          <rect x="17" y="26" width="5" height="5" fill="#064e3b" />
          {/* Shoes */}
          <rect x="9" y="30" width="6" height="2" fill="#0f172a" />
          <rect x="17" y="30" width="6" height="2" fill="#0f172a" />
        </svg>
      );

    case "inventory":
      // Inventory: Stock & Reservation Controller - Amber safety work-vest, warehouse cap, barcode scanner
      return (
        <svg viewBox="0 0 32 32" className="h-full w-full pixel-art" shapeRendering="crispEdges">
          {/* Cap */}
          <rect x="9" y="3" width="14" height="4" fill="#b45309" />
          <rect x="17" y="5" width="8" height="2" fill="#78350f" />
          {/* Face */}
          <rect x="10" y="7" width="12" height="8" fill="#fcd3a1" />
          {/* Focused eyes */}
          <rect x="12" y="9" width="2" height="2" fill="#1e293b" />
          <rect x="18" y="9" width="2" height="2" fill="#1e293b" />
          {/* Mouth */}
          <rect x="14" y="12" width="4" height="1" fill="#b45309" />
          {/* High-Vis Amber Vest */}
          <rect x="8" y="15" width="16" height="11" fill="#d97706" />
          {/* Reflective Stripes */}
          <rect x="10" y="17" width="12" height="2" fill="#fef08a" />
          <rect x="10" y="21" width="12" height="2" fill="#fef08a" />
          <rect x="6" y="17" width="3" height="7" fill="#78350f" />
          <rect x="23" y="17" width="3" height="7" fill="#78350f" />
          {/* Barcode Scanner in Hand */}
          <rect x="4" y="20" width="4" height="5" fill="#0f172a" />
          <rect x="3" y="21" width="1" height="2" fill="#ef4444" />
          {/* Hands */}
          <rect x="23" y="24" width="3" height="2" fill="#fcd3a1" />
          {/* Cargo Pants */}
          <rect x="10" y="26" width="5" height="4" fill="#451a03" />
          <rect x="17" y="26" width="5" height="4" fill="#451a03" />
          {/* Warehouse Boots */}
          <rect x="9" y="30" width="6" height="2" fill="#1c1917" />
          <rect x="17" y="30" width="6" height="2" fill="#1c1917" />
        </svg>
      );

    case "security":
      // Security & Policy: Defense Gatekeeper - Crimson tactical uniform, golden policy crest, security earpiece
      return (
        <svg viewBox="0 0 32 32" className="h-full w-full pixel-art" shapeRendering="crispEdges">
          {/* Security Beret */}
          <rect x="8" y="3" width="16" height="4" fill="#991b1b" />
          <rect x="6" y="5" width="18" height="2" fill="#7f1d1d" />
          {/* Gold Shield Badge on Beret */}
          <rect x="10" y="4" width="2" height="2" fill="#fbbf24" />
          {/* Face */}
          <rect x="10" y="7" width="12" height="8" fill="#fed7aa" />
          {/* Vigilant Eyes */}
          <rect x="12" y="9" width="3" height="1" fill="#0f172a" />
          <rect x="17" y="9" width="3" height="1" fill="#0f172a" />
          {/* Stern Mouth */}
          <rect x="14" y="12" width="4" height="1" fill="#7f1d1d" />
          {/* Earpiece wire */}
          <rect x="21" y="8" width="1" height="4" fill="#0f172a" />
          {/* Crimson Tactical Uniform */}
          <rect x="8" y="15" width="16" height="11" fill="#b91c1c" />
          <rect x="14" y="15" width="4" height="11" fill="#991b1b" />
          <rect x="6" y="16" width="3" height="8" fill="#7f1d1d" />
          <rect x="23" y="16" width="3" height="8" fill="#7f1d1d" />
          {/* Policy Shield Crest on Chest */}
          <rect x="10" y="17" width="3" height="3" fill="#f59e0b" />
          <rect x="11" y="18" width="1" height="1" fill="#ffffff" />
          {/* Hands */}
          <rect x="6" y="24" width="3" height="2" fill="#fed7aa" />
          <rect x="23" y="24" width="3" height="2" fill="#fed7aa" />
          {/* Trousers */}
          <rect x="10" y="26" width="5" height="4" fill="#450a0a" />
          <rect x="17" y="26" width="5" height="4" fill="#450a0a" />
          {/* Boots */}
          <rect x="9" y="30" width="6" height="2" fill="#0f172a" />
          <rect x="17" y="30" width="6" height="2" fill="#0f172a" />
        </svg>
      );

    case "analytics":
      // Analytics: Commerce & Metrics Tracker - Violet tech coat, metrics tablet, chart visor
      return (
        <svg viewBox="0 0 32 32" className="h-full w-full pixel-art" shapeRendering="crispEdges">
          {/* Sleek Hair */}
          <rect x="9" y="3" width="14" height="5" fill="#312e81" />
          {/* Face */}
          <rect x="10" y="8" width="12" height="7" fill="#fcd3a1" />
          {/* Holographic Chart Visor */}
          <rect x="11" y="9" width="10" height="3" fill="#7c3aed" />
          <rect x="12" y="10" width="2" height="1" fill="#c4b5fd" />
          <rect x="15" y="10" width="3" height="1" fill="#a78bfa" />
          <rect x="19" y="10" width="1" height="1" fill="#c4b5fd" />
          {/* Smile */}
          <rect x="14" y="13" width="4" height="1" fill="#6d28d9" />
          {/* Violet Tech Coat */}
          <rect x="8" y="15" width="16" height="11" fill="#6d28d9" />
          <rect x="13" y="15" width="6" height="5" fill="#f3e8ff" />
          <rect x="6" y="17" width="3" height="7" fill="#5b21b6" />
          <rect x="23" y="17" width="3" height="7" fill="#5b21b6" />
          {/* Analytics Chart Tablet in Hand */}
          <rect x="23" y="20" width="6" height="7" fill="#1e1b4b" />
          <rect x="24" y="21" width="4" height="1" fill="#a78bfa" />
          <rect x="24" y="23" width="2" height="2" fill="#38bdf8" />
          <rect x="26" y="24" width="2" height="2" fill="#34d399" />
          {/* Hands */}
          <rect x="6" y="24" width="3" height="2" fill="#fcd3a1" />
          {/* Dark Trousers */}
          <rect x="10" y="26" width="5" height="4" fill="#2e1065" />
          <rect x="17" y="26" width="5" height="4" fill="#2e1065" />
          {/* Clean Shoes */}
          <rect x="9" y="30" width="6" height="2" fill="#0f172a" />
          <rect x="17" y="30" width="6" height="2" fill="#0f172a" />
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
        return { label: "ACTIVE", color: "bg-blue-600/90 text-white border-blue-500" };
      case "investigating":
        return { label: "ANALYZING", color: "bg-indigo-600/90 text-white border-indigo-500" };
      case "communicating":
        return { label: "OFFERING", color: "bg-purple-600/90 text-white border-purple-500" };
      case "waiting_approval":
        return { label: "WAITING", color: "bg-amber-600/90 text-white border-amber-500 font-medium" };
      case "escalated":
        return { label: "ALERT", color: "bg-rose-600/90 text-white border-rose-500 font-medium" };
      case "completed":
        return { label: "DONE", color: "bg-emerald-600/90 text-white border-emerald-500" };
      case "error":
        return { label: "ERROR", color: "bg-red-600/90 text-white border-red-500" };
      default:
        return { label: "IDLE", color: "bg-slate-700/80 text-slate-300 border-slate-600" };
    }
  };

  const badge = getStatusBadge();

  return (
    <div
      onClick={onClick}
      className={cn(
        "group relative flex flex-col items-center cursor-pointer select-none transition-transform hover:scale-105",
        status === "communicating" && "translate-x-1",
        className
      )}
    >
      {/* Speech Bubble - Dialog Box */}
      {speechBubble ? (
        <div className="absolute -top-12 z-30 min-w-[130px] max-w-[210px] whitespace-normal border border-slate-600 bg-slate-900/95 px-2.5 py-1 text-center shadow-lg rounded">
          <p className="text-[0.68rem] font-medium leading-tight text-slate-100">
            {speechBubble}
          </p>
          {/* Tail */}
          <div className="absolute left-1/2 -bottom-[5px] -translate-x-1/2 w-2 h-1 bg-slate-600" />
          <div className="absolute left-1/2 -bottom-[4px] -translate-x-1/2 w-1 h-1 bg-slate-900" />
        </div>
      ) : null}

      {/* Status indicator badge */}
      <span
        className={cn(
          "mb-1 px-1.5 py-0.2 text-[0.52rem] font-semibold uppercase tracking-wider rounded border",
          badge.color
        )}
      >
        {badge.label}
      </span>

      {/* Avatar Container */}
      <div
        className={cn(
          "relative h-13 w-13 p-1 transition-all rounded-md border bg-slate-900/90 shadow-md"
        )}
        style={{
          borderColor: color,
        }}
      >
        <PixelAvatar agentId={agentId} color={color} />

        {/* Working dot indicator */}
        {status === "working" && (
          <div className="absolute -right-1 -top-1 flex h-2.5 w-2.5 items-center justify-center rounded-full bg-blue-500 border border-slate-900">
            <span className="h-1.5 w-1.5 rounded-full bg-white" />
          </div>
        )}

        {/* Waiting approval icon */}
        {status === "waiting_approval" && (
          <span className="absolute -right-2 -top-2 flex h-4 w-4 items-center justify-center rounded-full bg-amber-500 text-[0.55rem] font-bold text-slate-950 border border-slate-900 shadow">
            !
          </span>
        )}
      </div>

      {/* Character Label */}
      <div className="mt-1 flex flex-col items-center text-center">
        <span className="text-[0.7rem] font-semibold text-slate-100">
          {name}
        </span>
        {isDetailed && (
          <span className="text-[0.58rem] text-slate-400">
            {role}
          </span>
        )}
      </div>
    </div>
  );
}
