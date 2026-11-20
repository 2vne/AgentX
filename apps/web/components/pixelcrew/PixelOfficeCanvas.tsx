"use client";

import React, { useState } from "react";
import { cn } from "@/lib/cn";
import { PixelAvatar, AgentId, AgentStatus } from "./PixelCharacter";
import { PixelDeskOffice } from "./PixelDeskOffice";

export interface AgentDisplayState {
  id: AgentId;
  name: string;
  role_title: string;
  department: string;
  description: string;
  autonomous_limit_paise: number;
  capabilities: string[];
  color: string;
  avatar_slug: string;
  desk_coordinates: [number, number];
  state: {
    status: AgentStatus;
    current_task_id: string | null;
    target_agent_id: string | null;
    speech_bubble: string | null;
    position: [number, number];
    target_position?: [number, number] | null;
    updated_at?: string;
  };
}

interface PixelOfficeCanvasProps {
  agents: AgentDisplayState[];
  selectedAgentId: AgentId | null;
  onSelectAgent: (agentId: AgentId) => void;
  className?: string;
  onTriggerDemo?: () => void;
  isDemoRunning?: boolean;
}

export function PixelOfficeCanvas({
  agents,
  selectedAgentId,
  onSelectAgent,
  className,
  onTriggerDemo,
  isDemoRunning = false,
}: PixelOfficeCanvasProps) {
  const [viewMode, setViewMode] = useState<"pixel-desk" | "blueprint">("pixel-desk");
  const [hoveredRoom, setHoveredRoom] = useState<string | null>(null);
  const [hoveredAgentId, setHoveredAgentId] = useState<AgentId | null>(null);
  const [soundEnabled, setSoundEnabled] = useState(true);

  // Play retro 8-bit sound on click
  const playRetroBeep = (freq = 440, type: OscillatorType = "square") => {
    if (!soundEnabled || typeof window === "undefined") return;
    try {
      const ctx = new (window.AudioContext || (window as unknown as { webkitAudioContext: typeof AudioContext }).webkitAudioContext)();
      const osc = ctx.createOscillator();
      const gain = ctx.createGain();
      osc.type = type;
      osc.frequency.setValueAtTime(freq, ctx.currentTime);
      gain.gain.setValueAtTime(0.08, ctx.currentTime);
      gain.gain.exponentialRampToValueAtTime(0.001, ctx.currentTime + 0.12);
      osc.connect(gain);
      gain.connect(ctx.destination);
      osc.start();
      osc.stop(ctx.currentTime + 0.12);
    } catch {
      // AudioContext unavailable or blocked
    }
  };

  const handleSelect = (agentId: AgentId) => {
    playRetroBeep(580, "square");
    onSelectAgent(agentId);
  };

  // Pre-configured room coordinates on the 2D floorplan (Canvas dimensions: 900 x 620)
  const DEFAULT_POSITIONS: Record<AgentId, { x: number; y: number }> = {
    finance: { x: 215, y: 395 }, // Workstation Desk 1
    risk: { x: 135, y: 395 }, // Workstation Desk 2
    operations: { x: 215, y: 475 }, // Workstation Desk 3
    support: { x: 375, y: 300 }, // Hallway / Support Walkway
    sales: { x: 620, y: 155 }, // Strategy Room / Sofa
    human_manager: { x: 645, y: 390 }, // Conference Boardroom Executive Head
  };

  const ROOM_DESTINATIONS = {
    workstation: { name: "Workstations", coords: { x: 215, y: 395 } },
    breakroom: { name: "Coffee Lounge", coords: { x: 180, y: 120 } },
    boardroom: { name: "Boardroom", coords: { x: 630, y: 360 } },
    strategy: { name: "Strategy Suite", coords: { x: 620, y: 140 } },
    pathway: { name: "Corridor Pathway", coords: { x: 430, y: 320 } },
  };

  const [agentCoords, setAgentCoords] = useState<Record<AgentId, { x: number; y: number }>>(DEFAULT_POSITIONS);

  const getAgentPos = (agentId: AgentId): { x: number; y: number } => {
    return agentCoords[agentId] || DEFAULT_POSITIONS[agentId] || { x: 430, y: 320 };
  };

  // Move agent to a specific room or pathway
  const dispatchAgent = (agentId: AgentId, target: { x: number; y: number }) => {
    playRetroBeep(640, "square");
    setAgentCoords((prev) => ({
      ...prev,
      [agentId]: target,
    }));
  };

  const resetAllToDesks = () => {
    playRetroBeep(480, "square");
    setAgentCoords(DEFAULT_POSITIONS);
  };

  // Demo sequence: agents walk along pathways into the boardroom
  const handleTriggerDemoWithWalk = () => {
    playRetroBeep(720, "triangle");
    setAgentCoords((prev) => ({
      ...prev,
      finance: { x: 575, y: 345 },
      risk: { x: 615, y: 345 },
      operations: { x: 655, y: 345 },
      support: { x: 430, y: 370 },
    }));

    if (onTriggerDemo) {
      onTriggerDemo();
    }

    setTimeout(() => {
      setAgentCoords(DEFAULT_POSITIONS);
    }, 12000);
  };

  return (
    <div
      className={cn(
        "relative w-full border-2 border-[#00f0ff] bg-[#070b12] p-4 shadow-[4px_4px_0px_#000000,0_0_15px_rgba(0,240,255,0.2)] select-none",
        className
      )}
    >
      {/* Top Banner / CRT Status Bar */}
      <div className="mb-3 flex flex-wrap items-center justify-between gap-3 border-b-2 border-zinc-800 pb-3">
        <div className="flex items-center gap-2.5">
          <span className="h-2.5 w-2.5 bg-[#00ff66] animate-ping shadow-[0_0_8px_#00ff66]" />
          <span className="pixel-font text-xs font-bold uppercase tracking-wider text-[#00ff66]">
            Operational Floorplan
          </span>
          <span className="border border-[#00ff66] bg-[#00ff66]/15 px-1.5 py-0.2 text-[0.55rem] font-bold text-[#00ff66] pixel-font">
            LIVE
          </span>
        </div>

        <div className="flex items-center gap-3 text-[0.62rem] pixel-font text-zinc-400">
          <div className="flex items-center border border-zinc-700 bg-zinc-900 p-0.5">
            <button
              onClick={() => setViewMode("pixel-desk")}
              className={cn(
                "px-2 py-0.5 transition-colors",
                viewMode === "pixel-desk"
                  ? "bg-[#00ff66] text-black font-bold"
                  : "text-zinc-400 hover:text-white"
              )}
            >
              PIXEL-DESK SPRITES
            </button>
            <button
              onClick={() => setViewMode("blueprint")}
              className={cn(
                "px-2 py-0.5 transition-colors",
                viewMode === "blueprint"
                  ? "bg-[#00f0ff] text-black font-bold"
                  : "text-zinc-400 hover:text-white"
              )}
            >
              BLUEPRINT
            </button>
          </div>

          <span className="text-[#00f0ff] font-bold">
            {hoveredRoom ? `ROOM: ${hoveredRoom.toUpperCase()}` : viewMode === "pixel-desk" ? "GRID: 864×800" : "GRID: 900×620"}
          </span>
          <span className="text-[#ffe600]">
            ACTIVE: {agents.length}
          </span>
          <button
            onClick={() => setSoundEnabled(!soundEnabled)}
            className="border border-zinc-700 bg-zinc-900 px-2 py-0.5 text-[0.6rem] text-zinc-300 hover:border-[#00f0ff] hover:text-[#00f0ff]"
          >
            {soundEnabled ? "SFX: ON" : "SFX: MUTED"}
          </button>
          <button
            onClick={resetAllToDesks}
            className="border border-zinc-700 bg-zinc-900 px-2 py-0.5 text-[0.6rem] text-zinc-300 hover:border-[#ffe600] hover:text-[#ffe600]"
          >
            RESET DESKS
          </button>
          {onTriggerDemo && (
            <button
              onClick={handleTriggerDemoWithWalk}
              disabled={isDemoRunning}
              className="border-2 border-[#00ff66] bg-[#00ff66]/20 px-2.5 py-0.5 text-[0.65rem] font-bold text-[#00ff66] hover:bg-[#00ff66] hover:text-black transition-all disabled:opacity-50"
            >
              {isDemoRunning ? "EXECUTING..." : "▶ RUN DEMO"}
            </button>
          )}
        </div>
      </div>

      {/* Main Floorplan Viewport: Either Pixel-Agent-Desk Canvas or Vector Blueprint */}
      {viewMode === "pixel-desk" ? (
        <PixelDeskOffice
          agents={agents}
          selectedAgentId={selectedAgentId}
          onSelectAgent={handleSelect}
          onHoverAgent={setHoveredAgentId}
          soundEnabled={soundEnabled}
        />
      ) : (
        /* SVG Canvas Floorplan Blueprint View */
        <div className="relative w-full aspect-[900/620] overflow-hidden border-2 border-zinc-800 bg-[#141b24] shadow-inner">
          <svg
            viewBox="0 0 900 620"
            className="h-full w-full pixel-art"
            shapeRendering="crispEdges"
          >
          <defs>
            {/* Checkered Floor Pattern for Workstation Area */}
            <pattern id="checkeredFloor" width="32" height="32" patternUnits="userSpaceOnUse">
              <rect x="0" y="0" width="16" height="16" fill="#303844" />
              <rect x="16" y="0" width="16" height="16" fill="#e2e8f0" />
              <rect x="0" y="16" width="16" height="16" fill="#e2e8f0" />
              <rect x="16" y="16" width="16" height="16" fill="#303844" />
              <line x1="0" y1="0" x2="32" y2="0" stroke="#252c37" strokeWidth="1" />
              <line x1="0" y1="0" x2="0" y2="32" stroke="#252c37" strokeWidth="1" />
            </pattern>

            {/* Parquet / Wood Planks Pattern for Hallways & Breakroom */}
            <pattern id="parquetFloor" width="40" height="20" patternUnits="userSpaceOnUse">
              <rect x="0" y="0" width="40" height="20" fill="#d4be98" />
              <rect x="0" y="0" width="20" height="10" fill="#c7b189" />
              <rect x="20" y="10" width="20" height="10" fill="#c7b189" />
              <line x1="0" y1="10" x2="40" y2="10" stroke="#b49d74" strokeWidth="1" />
              <line x1="20" y1="0" x2="20" y2="10" stroke="#b49d74" strokeWidth="1" />
              <line x1="0" y1="10" x2="0" y2="20" stroke="#b49d74" strokeWidth="1" />
            </pattern>

            {/* Slate Blue Boardroom Floor */}
            <pattern id="boardroomFloor" width="30" height="30" patternUnits="userSpaceOnUse">
              <rect x="0" y="0" width="30" height="30" fill="#444c5a" />
              <line x1="0" y1="0" x2="30" y2="0" stroke="#373e4a" strokeWidth="1" />
              <line x1="0" y1="0" x2="0" y2="30" stroke="#373e4a" strokeWidth="1" />
            </pattern>

            {/* Outdoor Grass Pattern */}
            <pattern id="grassGround" width="16" height="16" patternUnits="userSpaceOnUse">
              <rect width="16" height="16" fill="#7ba05b" />
              <rect x="4" y="2" width="2" height="4" fill="#6a8e4c" />
              <rect x="12" y="10" width="2" height="4" fill="#6a8e4c" />
            </pattern>
          </defs>

          {/* 1. OUTDOOR AREA & PINE TREES (Bottom Panorama) */}
          <rect x="0" y="550" width="900" height="70" fill="url(#grassGround)" />
          {/* Row of Pine Trees along the bottom garden */}
          {[30, 80, 130, 180, 230, 280, 330, 380, 430, 480, 530, 580, 630, 680, 730, 780, 830].map((tx) => (
            <g key={tx} transform={`translate(${tx}, 545)`}>
              {/* Trunk */}
              <rect x="10" y="32" width="6" height="14" fill="#543d2b" />
              {/* Tree Foliage Layers */}
              <polygon points="13,0 0,16 26,16" fill="#3b6932" />
              <polygon points="13,10 2,24 24,24" fill="#437739" />
              <polygon points="13,18 4,34 22,34" fill="#4c8541" />
            </g>
          ))}

          {/* Panoramic Glass Window along bottom wall */}
          <rect x="40" y="534" width="820" height="16" fill="#a5d8e6" opacity="0.65" />
          <line x1="40" y1="534" x2="860" y2="534" stroke="#4a5568" strokeWidth="3" />
          <line x1="40" y1="550" x2="860" y2="550" stroke="#4a5568" strokeWidth="3" />
          {/* Glass Mullions */}
          {[160, 280, 400, 520, 640, 760].map((mx) => (
            <line key={mx} x1={mx} y1="534" x2={mx} y2="550" stroke="#718096" strokeWidth="2" />
          ))}

          {/* 2. BASE INTERIOR FLOORING */}
          {/* Hallways / Corridors with Parquet Wood Planks */}
          <rect x="40" y="30" width="820" height="504" fill="url(#parquetFloor)" />

          {/* ROOM A: Workstation Floor (Bottom Left) — Checkered Tiles */}
          <rect
            x="40"
            y="320"
            width="340"
            height="214"
            fill="url(#checkeredFloor)"
            onMouseEnter={() => setHoveredRoom("Finance & Ops Workstations")}
            onMouseLeave={() => setHoveredRoom(null)}
          />

          {/* ROOM B: Conference Boardroom (Center Right) — Slate Blue Tiles */}
          <rect
            x="500"
            y="230"
            width="360"
            height="304"
            fill="url(#boardroomFloor)"
            onMouseEnter={() => setHoveredRoom("Executive Conference Boardroom")}
            onMouseLeave={() => setHoveredRoom(null)}
          />

          {/* ROOM C: Breakroom / Coffee Lounge (Top Left) — Wood + Floral Rug */}
          <rect
            x="40"
            y="30"
            width="340"
            height="180"
            fill="url(#parquetFloor)"
            onMouseEnter={() => setHoveredRoom("Coffee Lounge & Breakroom")}
            onMouseLeave={() => setHoveredRoom(null)}
          />
          {/* Lounge Welcome Rug */}
          <rect x="140" y="70" width="140" height="100" fill="#e5c07b" stroke="#c9a35e" strokeWidth="3" />

          {/* ROOM D: Strategy & Executive Lounge (Top Right) */}
          <rect
            x="460"
            y="30"
            width="400"
            height="180"
            fill="url(#parquetFloor)"
            onMouseEnter={() => setHoveredRoom("Commercial Strategy Lounge")}
            onMouseLeave={() => setHoveredRoom(null)}
          />
          {/* Modern Green Lounge Rug */}
          <rect x="520" y="60" width="220" height="120" fill="#5b8266" stroke="#44634d" strokeWidth="3" />

          {/* 3. WALLS & DOORWAYS (Thick pixel walls matching reference image) */}
          {/* Exterior Perimeter Walls */}
          <rect x="36" y="26" width="828" height="8" fill="#e2d8c3" stroke="#2d3748" strokeWidth="2" />
          <rect x="36" y="26" width="8" height="512" fill="#d1c4ab" stroke="#2d3748" strokeWidth="2" />
          <rect x="856" y="26" width="8" height="512" fill="#d1c4ab" stroke="#2d3748" strokeWidth="2" />

          {/* Horizontal Dividing Wall 1 (Below Breakroom: y=210) */}
          <rect x="40" y="210" width="240" height="12" fill="#e2d8c3" stroke="#2d3748" strokeWidth="2" />
          {/* Doorway to Breakroom: x=280 to x=340 is open! */}

          {/* Vertical Dividing Wall 1 (Between Workstations & Hallway: x=380, y=210 to y=534) */}
          <rect x="380" y="210" width="12" height="170" fill="#e2d8c3" stroke="#2d3748" strokeWidth="2" />
          {/* Doorway to Workstation room at y=380 to y=440 is open! */}
          <rect x="380" y="440" width="12" height="94" fill="#e2d8c3" stroke="#2d3748" strokeWidth="2" />

          {/* Vertical Dividing Wall 2 (Between Strategy Room & Top Hallway: x=460, y=30 to y=210) */}
          <rect x="460" y="30" width="12" height="110" fill="#e2d8c3" stroke="#2d3748" strokeWidth="2" />
          {/* Doorway to Strategy room: y=140 to y=200 is open! */}

          {/* Horizontal Dividing Wall 2 (Between Strategy Room & Boardroom: y=210, x=460 to x=860) */}
          <rect x="460" y="210" width="400" height="12" fill="#e2d8c3" stroke="#2d3748" strokeWidth="2" />

          {/* Vertical Dividing Wall 3 (Between Hallway & Boardroom: x=500, y=210 to y=534) */}
          <rect x="500" y="210" width="12" height="130" fill="#e2d8c3" stroke="#2d3748" strokeWidth="2" />
          {/* Doorway to Boardroom: y=340 to y=410 is open! */}
          <rect x="500" y="410" width="12" height="124" fill="#e2d8c3" stroke="#2d3748" strokeWidth="2" />

          {/* 4. CENTRAL HALLWAY STAIRCASE (Matching reference stairs) */}
          <g transform="translate(398, 90)">
            <rect x="0" y="0" width="56" height="90" fill="#a08058" stroke="#2d3748" strokeWidth="2" />
            {/* Stair Steps */}
            {[0, 14, 28, 42, 56, 70, 84].map((sy, i) => (
              <g key={i}>
                <rect x="2" y={sy} width="52" height="10" fill={i % 2 === 0 ? "#cbb085" : "#b79a6d"} />
                <line x1="2" y1={sy} x2="54" y2={sy} stroke="#7b613e" strokeWidth="1" />
              </g>
            ))}
            {/* Railing */}
            <line x1="2" y1="0" x2="2" y2="90" stroke="#4a3520" strokeWidth="3" />
            <line x1="54" y1="0" x2="54" y2="90" stroke="#4a3520" strokeWidth="3" />
          </g>

          {/* Hallway Water Cooler & Notice Board */}
          <g transform="translate(405, 235)">
            <rect x="0" y="10" width="16" height="22" fill="#cbd5e1" stroke="#334155" strokeWidth="1" />
            <rect x="3" y="0" width="10" height="12" fill="#38bdf8" />
            <circle cx="8" cy="6" r="2" fill="#e0f2fe" />
          </g>

          {/* 5. FURNITURE & PROPS */}

          {/* --- ROOM A: WORKSTATION OFFICE (Bottom Left) --- */}
          {/* Desk 1 (Top Dual-Workstation) */}
          <g transform="translate(90, 360)">
            {/* Long White Desk Surface */}
            <rect x="0" y="0" width="230" height="50" fill="#f8fafc" stroke="#475569" strokeWidth="2" />
            <line x1="115" y1="0" x2="115" y2="50" stroke="#cbd5e1" strokeWidth="1" strokeDasharray="3 3" />
            {/* Partition divider */}
            <rect x="0" y="24" width="230" height="4" fill="#00f0ff" opacity="0.8" />

            {/* Left Computer (Risk Desk) */}
            <rect x="30" y="4" width="28" height="16" fill="#1e293b" stroke="#000" strokeWidth="1" />
            <rect x="32" y="6" width="24" height="12" fill="#ff0055" />
            <rect x="40" y="20" width="8" height="3" fill="#64748b" />
            {/* Keyboard */}
            <rect x="30" y="32" width="26" height="10" fill="#cbd5e1" stroke="#475569" strokeWidth="1" />

            {/* Right Computer (Finance Desk) */}
            <rect x="150" y="4" width="28" height="16" fill="#1e293b" stroke="#000" strokeWidth="1" />
            <rect x="152" y="6" width="24" height="12" fill="#00ff66" />
            <rect x="160" y="20" width="8" height="3" fill="#64748b" />
            {/* Keyboard */}
            <rect x="150" y="32" width="26" height="10" fill="#cbd5e1" stroke="#475569" strokeWidth="1" />
          </g>

          {/* Desk 2 (Bottom Dual-Workstation) */}
          <g transform="translate(90, 445)">
            <rect x="0" y="0" width="230" height="50" fill="#f8fafc" stroke="#475569" strokeWidth="2" />
            <rect x="0" y="24" width="230" height="4" fill="#a855f7" opacity="0.8" />
            {/* Left Computer (Support Desk) */}
            <rect x="30" y="4" width="28" height="16" fill="#1e293b" stroke="#000" strokeWidth="1" />
            <rect x="32" y="6" width="24" height="12" fill="#00f0ff" />
            <rect x="30" y="32" width="26" height="10" fill="#cbd5e1" stroke="#475569" strokeWidth="1" />
            {/* Right Computer (Operations Desk) */}
            <rect x="150" y="4" width="28" height="16" fill="#1e293b" stroke="#000" strokeWidth="1" />
            <rect x="152" y="6" width="24" height="12" fill="#a855f7" />
            <rect x="150" y="32" width="26" height="10" fill="#cbd5e1" stroke="#475569" strokeWidth="1" />
          </g>

          {/* --- ROOM B: CONFERENCE BOARDROOM (Center Right) --- */}
          {/* Big Whiteboard / Screen on wall */}
          <g transform="translate(580, 224)">
            <rect x="0" y="0" width="200" height="18" fill="#1e293b" stroke="#00f0ff" strokeWidth="2" />
            <text x="100" y="13" fill="#00f0ff" fontSize="9" textAnchor="middle" fontFamily="Silkscreen" fontWeight="bold">
              BOARDROOM REVENUE / RISK KPI
            </text>
          </g>

          {/* Large White Conference Table */}
          <g transform="translate(560, 310)">
            <rect x="0" y="0" width="240" height="120" fill="#f8fafc" stroke="#334155" strokeWidth="3" />
            {/* Center conference table power box */}
            <rect x="90" y="45" width="60" height="30" fill="#e2e8f0" stroke="#94a3b8" strokeWidth="1" />
            <circle cx="110" cy="60" r="3" fill="#3b82f6" />
            <circle cx="130" cy="60" r="3" fill="#10b981" />

            {/* Top Conference Chairs (3) */}
            {[30, 105, 180].map((cx) => (
              <g key={cx} transform={`translate(${cx}, -22)`}>
                <rect x="0" y="0" width="30" height="18" fill="#52796f" stroke="#2f3e46" strokeWidth="2" />
                <rect x="5" y="18" width="20" height="4" fill="#354f52" />
              </g>
            ))}

            {/* Bottom Conference Chairs (3) */}
            {[30, 105, 180].map((cx) => (
              <g key={cx} transform={`translate(${cx}, 120)`}>
                <rect x="5" y="0" width="20" height="4" fill="#354f52" />
                <rect x="0" y="4" width="30" height="18" fill="#52796f" stroke="#2f3e46" strokeWidth="2" />
              </g>
            ))}

            {/* Left & Right Head Chairs */}
            <g transform="translate(-24, 45)">
              <rect x="0" y="0" width="20" height="30" fill="#52796f" stroke="#2f3e46" strokeWidth="2" />
            </g>
            <g transform="translate(244, 45)">
              <rect x="0" y="0" width="20" height="30" fill="#e63946" stroke="#1d3557" strokeWidth="2" />
            </g>
          </g>

          {/* --- ROOM C: BREAKROOM / COFFEE LOUNGE (Top Left) --- */}
          {/* Coffee & Espresso Counter on top wall */}
          <g transform="translate(70, 36)">
            <rect x="0" y="0" width="100" height="25" fill="#5a3d28" stroke="#3d2719" strokeWidth="2" />
            {/* Espresso Machine */}
            <rect x="15" y="3" width="24" height="18" fill="#e2e8f0" stroke="#475569" strokeWidth="1" />
            <rect x="21" y="8" width="12" height="6" fill="#000" />
            {/* Coffee Cups */}
            <circle cx="55" cy="12" r="4" fill="#ffffff" stroke="#94a3b8" />
            <circle cx="70" cy="12" r="4" fill="#fde047" stroke="#ca8a04" />
          </g>

          {/* Two Yellow Armchairs & Coffee Table */}
          <g transform="translate(170, 85)">
            {/* Armchair 1 */}
            <rect x="0" y="0" width="34" height="34" fill="#e5c07b" stroke="#b48c3b" strokeWidth="2" />
            <rect x="4" y="6" width="26" height="22" fill="#d8a84e" />
            {/* Coffee Table */}
            <rect x="44" y="6" width="26" height="22" fill="#8d6e63" stroke="#5d4037" strokeWidth="1" />
            <circle cx="57" cy="17" r="3" fill="#ffffff" />
            {/* Armchair 2 */}
            <rect x="80" y="0" width="34" height="34" fill="#e5c07b" stroke="#b48c3b" strokeWidth="2" />
            <rect x="84" y="6" width="26" height="22" fill="#d8a84e" />
          </g>

          {/* Potted Monstera / Ficus Plants */}
          <g transform="translate(60, 160)">
            <rect x="4" y="14" width="16" height="16" fill="#c27ba0" stroke="#7a3e5c" strokeWidth="1" />
            <circle cx="12" cy="10" r="10" fill="#2d6a4f" />
            <circle cx="7" cy="6" r="6" fill="#40916c" />
            <circle cx="17" cy="6" r="6" fill="#52b788" />
          </g>

          {/* --- ROOM D: STRATEGY & SOFA LOUNGE (Top Right) --- */}
          {/* Wall-Mounted TV / Presentation Display */}
          <g transform="translate(600, 32)">
            <rect x="0" y="0" width="120" height="12" fill="#0f172a" stroke="#00f0ff" strokeWidth="1" />
            <line x1="10" y1="6" x2="110" y2="6" stroke="#00f0ff" strokeWidth="2" />
          </g>

          {/* Olive-Green Sofa & Coffee Table */}
          <g transform="translate(560, 80)">
            {/* Large Sofa */}
            <rect x="0" y="0" width="140" height="42" fill="#6f9372" stroke="#44634d" strokeWidth="2" />
            <rect x="6" y="8" width="128" height="28" fill="#577a5a" />
            {/* Cushions */}
            <rect x="12" y="12" width="34" height="20" fill="#6f9372" />
            <rect x="52" y="12" width="34" height="20" fill="#6f9372" />
            <rect x="92" y="12" width="34" height="20" fill="#6f9372" />

            {/* Oval Glass Coffee Table */}
            <ellipse cx="70" cy="62" rx="38" ry="14" fill="#a5d8e6" opacity="0.75" stroke="#475569" strokeWidth="1.5" />
          </g>

          {/* Tall Bookshelf on Right Wall */}
          <g transform="translate(830, 60)">
            <rect x="0" y="0" width="22" height="100" fill="#543d2b" stroke="#2e1f14" strokeWidth="2" />
            {[18, 38, 58, 78].map((sy) => (
              <line key={sy} x1="2" y1={sy} x2="20" y2={sy} stroke="#3e2717" strokeWidth="2" />
            ))}
            {/* Books in Shelf */}
            <rect x="4" y="4" width="4" height="14" fill="#e63946" />
            <rect x="9" y="4" width="4" height="14" fill="#457b9d" />
            <rect x="14" y="4" width="4" height="14" fill="#f4a261" />
            <rect x="4" y="24" width="5" height="14" fill="#2a9d8f" />
            <rect x="10" y="24" width="6" height="14" fill="#e76f51" />
          </g>

          {/* Potted Tall Plant in Corner */}
          <g transform="translate(485, 50)">
            <rect x="4" y="20" width="16" height="16" fill="#8d6e63" stroke="#4e342e" strokeWidth="1" />
            <circle cx="12" cy="14" r="12" fill="#2d6a4f" />
            <circle cx="12" cy="4" r="8" fill="#52b788" />
          </g>

          {/* 6. CORRIDOR PATHWAY RUNWAY TILES & ILLUMINATED WAYPOINTS */}
          {/* Main Central Corridor Pathway Planks */}
          <g>
            {/* Pathway floor highlight */}
            <rect x="400" y="180" width="60" height="350" fill="#00f0ff" opacity="0.08" />
            <rect x="280" y="390" width="130" height="40" fill="#00f0ff" opacity="0.08" />
            <rect x="450" y="350" width="80" height="40" fill="#00f0ff" opacity="0.08" />

            {/* Runway Guide Cross-Lines along Central Hallway */}
            {[200, 230, 260, 290, 320, 350, 380, 410, 440, 470, 500].map((py) => (
              <g key={py}>
                <line x1="410" y1={py} x2="450" y2={py} stroke="#00f0ff" strokeWidth="1.5" opacity="0.4" strokeDasharray="3 3" />
                <circle cx="430" cy={py} r="1.5" fill="#ffe600" opacity="0.8" />
              </g>
            ))}

            {/* Pathway to Workstations Runway */}
            {[300, 330, 360, 390].map((px) => (
              <circle key={px} cx={px} cy="410" r="1.5" fill="#00ff66" opacity="0.8" />
            ))}

            {/* Pathway to Boardroom Runway */}
            {[470, 490, 510, 530].map((px) => (
              <circle key={px} cx={px} cy="370" r="1.5" fill="#ff007f" opacity="0.8" />
            ))}

            {/* Glowing Dotted Pathway Network Lines */}
            <g opacity="0.45">
              <line x1="280" y1="410" x2="430" y2="410" stroke="#00ff66" strokeWidth="2" strokeDasharray="4 4" />
              <line x1="430" y1="410" x2="430" y2="180" stroke="#00f0ff" strokeWidth="2" strokeDasharray="4 4" />
              <line x1="430" y1="370" x2="550" y2="370" stroke="#ff007f" strokeWidth="2" strokeDasharray="4 4" />
              <line x1="430" y1="180" x2="280" y2="180" stroke="#ffe600" strokeWidth="2" strokeDasharray="4 4" />
              <line x1="430" y1="180" x2="550" y2="180" stroke="#00f0ff" strokeWidth="2" strokeDasharray="4 4" />
            </g>
          </g>

          {/* DOORWAY NEON SIGNBOARDS */}
          {/* 1. Breakroom Door Sign (Top-Left) */}
          <g transform="translate(260, 205)">
            <rect x="0" y="0" width="84" height="12" fill="#060b12" stroke="#ffe600" strokeWidth="1.5" />
            <text x="42" y="9" fill="#ffe600" fontSize="6.5" textAnchor="middle" fontFamily="Silkscreen" fontWeight="bold">
              ☕ COFFEE BREAK
            </text>
          </g>

          {/* 2. Strategy Room Door Sign (Top-Right) */}
          <g transform="translate(450, 195)">
            <rect x="0" y="0" width="76" height="12" fill="#060b12" stroke="#00f0ff" strokeWidth="1.5" />
            <text x="38" y="9" fill="#00f0ff" fontSize="6.5" textAnchor="middle" fontFamily="Silkscreen" fontWeight="bold">
              💡 STRATEGY HUB
            </text>
          </g>

          {/* 3. Workstations Door Sign (Bottom-Left) */}
          <g transform="translate(345, 375)">
            <rect x="0" y="0" width="80" height="12" fill="#060b12" stroke="#00ff66" strokeWidth="1.5" />
            <text x="40" y="9" fill="#00ff66" fontSize="6.5" textAnchor="middle" fontFamily="Silkscreen" fontWeight="bold">
              ▦ WORKSTATIONS
            </text>
          </g>

          {/* 4. Boardroom Door Sign (Center-Right) */}
          <g transform="translate(485, 335)">
            <rect x="0" y="0" width="76" height="12" fill="#060b12" stroke="#ff007f" strokeWidth="1.5" />
            <text x="38" y="9" fill="#ff007f" fontSize="6.5" textAnchor="middle" fontFamily="Silkscreen" fontWeight="bold">
              ★ BOARDROOM
            </text>
          </g>

          {/* 7. INTERACTIVE AGENT CHARACTERS IN THE OFFICE */}
          {agents.map((agent) => {
            const pos = getAgentPos(agent.id);
            const isSelected = selectedAgentId === agent.id;
            const isHovered = hoveredAgentId === agent.id;
            const status = agent.state.status || "idle";
            const bubble = agent.state.speech_bubble;

            return (
              <g
                key={agent.id}
                transform={`translate(${pos.x}, ${pos.y})`}
                onClick={() => handleSelect(agent.id)}
                onMouseEnter={() => setHoveredAgentId(agent.id)}
                onMouseLeave={() => setHoveredAgentId(null)}
                className="cursor-pointer"
                style={{
                  transition: "transform 0.9s cubic-bezier(0.25, 1, 0.5, 1)",
                  filter: isSelected ? "drop-shadow(0 0 10px #00f0ff)" : "none",
                }}
              >
                {/* Agent Selection Ring / Halo on Floor */}
                <ellipse
                  cx="16"
                  cy="28"
                  rx="18"
                  ry="9"
                  fill={isSelected ? `${agent.color}55` : "rgba(0,0,0,0.35)"}
                  stroke={isSelected ? agent.color : "transparent"}
                  strokeWidth="2"
                />

                {/* Character Sprite Container (32x32) */}
                <g className={status === "working" ? "animate-pixel-bounce" : ""}>
                  <foreignObject x="0" y="-4" width="32" height="32">
                    <div className="h-full w-full">
                      <PixelAvatar agentId={agent.id} color={agent.color} />
                    </div>
                  </foreignObject>
                </g>

                {/* Overhead Handle / Badge Tag */}
                <g transform="translate(16, -10)">
                  <rect
                    x="-42"
                    y="-10"
                    width="84"
                    height="12"
                    fill="#05080c"
                    stroke={isSelected ? "#00f0ff" : agent.color}
                    strokeWidth="1.5"
                  />
                  <text
                    x="0"
                    y="-1"
                    fill={isSelected ? "#00f0ff" : "#e6f8f0"}
                    fontSize="7"
                    textAnchor="middle"
                    fontFamily="Silkscreen"
                    fontWeight="bold"
                  >
                    {agent.name.toUpperCase().replace(" AGENT", "")} [{status.toUpperCase()}]
                  </text>
                </g>

                {/* Speech Bubble (RPG Style) */}
                {(bubble || isHovered) && (
                  <g transform="translate(16, -34)">
                    <rect
                      x="-70"
                      y="-16"
                      width="140"
                      height="20"
                      fill="#060b12"
                      stroke="#00ff66"
                      strokeWidth="2"
                      filter="drop-shadow(2px 2px 0px #000)"
                    />
                    {/* Speech tail */}
                    <polygon points="-4,4 4,4 0,8" fill="#00ff66" />
                    <text
                      x="0"
                      y="-3"
                      fill="#00ff66"
                      fontSize="7.5"
                      textAnchor="middle"
                      fontFamily="Silkscreen"
                      fontWeight="bold"
                    >
                      {bubble || "Standing by at desk."}
                    </text>
                  </g>
                )}
              </g>
            );
          })}
        </svg>
      </div>
      )}

      {/* DISPATCH CONTROLLER & ROOM SELECTOR HUD (When agent is selected or floor actions) */}
      <div className="mt-3 flex flex-wrap items-center justify-between gap-3 border-t-2 border-zinc-800 pt-3 text-[0.62rem] pixel-font">
        <div className="flex flex-wrap items-center gap-2">
          <span className="text-zinc-400 font-bold">
            {selectedAgentId ? `DISPATCH [${selectedAgentId.toUpperCase()}]:` : "ROOM PATHWAYS:"}
          </span>
          <button
            onClick={() => selectedAgentId && dispatchAgent(selectedAgentId, ROOM_DESTINATIONS.workstation.coords)}
            className="border border-blue-500/70 bg-blue-950/50 px-2 py-0.5 text-blue-300 hover:bg-blue-900 hover:text-white transition-colors"
          >
            [1] WORKSTATIONS
          </button>
          <button
            onClick={() => selectedAgentId && dispatchAgent(selectedAgentId, ROOM_DESTINATIONS.breakroom.coords)}
            className="border border-emerald-500/70 bg-emerald-950/50 px-2 py-0.5 text-emerald-300 hover:bg-emerald-900 hover:text-white transition-colors"
          >
            [2] COFFEE LOUNGE
          </button>
          <button
            onClick={() => selectedAgentId && dispatchAgent(selectedAgentId, ROOM_DESTINATIONS.boardroom.coords)}
            className="border border-pink-500/70 bg-pink-950/50 px-2 py-0.5 text-pink-300 hover:bg-pink-900 hover:text-white transition-colors"
          >
            [3] BOARDROOM
          </button>
          <button
            onClick={() => selectedAgentId && dispatchAgent(selectedAgentId, ROOM_DESTINATIONS.strategy.coords)}
            className="border border-amber-500/70 bg-amber-950/50 px-2 py-0.5 text-amber-300 hover:bg-amber-900 hover:text-white transition-colors"
          >
            [4] STRATEGY SOFA
          </button>
          <button
            onClick={() => selectedAgentId && dispatchAgent(selectedAgentId, ROOM_DESTINATIONS.pathway.coords)}
            className="border border-cyan-500/70 bg-cyan-950/50 px-2 py-0.5 text-cyan-300 hover:bg-cyan-900 hover:text-white transition-colors"
          >
            [5] CORRIDOR PATHWAY
          </button>
        </div>

        <div className="flex items-center gap-2 text-zinc-400">
          <span>{selectedAgentId ? "CLICK ANY ROOM TO DISPATCH AGENT" : "CLICK AN AGENT TO DISPATCH"}</span>
        </div>
      </div>
    </div>
  );
}
