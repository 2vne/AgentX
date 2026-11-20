"use client";

import React, { useEffect, useState, useRef } from "react";
import Link from "next/link";
import { API_BASE, api } from "@/lib/api";
import { PixelOfficeCanvas, AgentDisplayState } from "@/components/pixelcrew/PixelOfficeCanvas";
import { AgentDetailPanel } from "@/components/pixelcrew/AgentDetailPanel";
import { SystemRoster } from "@/components/pixelcrew/SystemRoster";
import { LiveActivityFeed, AgentEventItem } from "@/components/pixelcrew/LiveActivityFeed";
import { AgentId } from "@/components/pixelcrew/PixelCharacter";

export default function PixelOfficePage() {
  const [agents, setAgents] = useState<AgentDisplayState[]>([]);
  const [events, setEvents] = useState<AgentEventItem[]>([]);
  const [selectedAgentId, setSelectedAgentId] = useState<AgentId | null>("finance");
  const [isConnected, setIsConnected] = useState<boolean>(false);
  const [isDemoRunning, setIsDemoRunning] = useState<boolean>(false);
  const [pendingApprovalsCount, setPendingApprovalsCount] = useState<number>(0);
  const [actionNotice, setActionNotice] = useState<string | null>(null);
  const [activeRightTab, setActiveRightTab] = useState<"roster" | "activity">("roster");

  const eventSourceRef = useRef<EventSource | null>(null);

  // 1. Initial Load: Fetch Agents, Recent Events, and Pending Approvals
  const loadData = async () => {
    try {
      const [agentsRes, eventsRes, approvalsRes] = await Promise.all([
        api.get<{ agents: AgentDisplayState[] }>("/api/pixelcrew/agents"),
        api.get<{ events: AgentEventItem[] }>("/api/pixelcrew/events?limit=30"),
        api.get<{ count: number }>("/api/pixelcrew/approvals"),
      ]);

      setAgents(agentsRes.agents);
      setEvents(eventsRes.events);
      setPendingApprovalsCount(approvalsRes.count);
    } catch (err) {
      console.error("Failed to load initial PixelCrew data:", err);
    }
  };

  useEffect(() => {
    loadData();

    // 2. Real-Time SSE Subscription
    const sseUrl = `${API_BASE}/api/pixelcrew/events/stream`;
    const es = new EventSource(sseUrl);
    eventSourceRef.current = es;

    es.onopen = () => {
      setIsConnected(true);
    };

    es.addEventListener("connected", () => {
      setIsConnected(true);
    });

    es.addEventListener("agent_event", (e: MessageEvent) => {
      try {
        const newEvent: AgentEventItem = JSON.parse(e.data);
        setEvents((prev) => [newEvent, ...prev.slice(0, 49)]);

        // Update corresponding agent's live visual state
        setAgents((prevAgents) =>
          prevAgents.map((agent) => {
            if (agent.id === newEvent.agent_id) {
              return {
                ...agent,
                state: {
                  ...agent.state,
                  speech_bubble: newEvent.speech_bubble ?? agent.state.speech_bubble,
                  status:
                    newEvent.type === "approval_required"
                      ? "waiting_approval"
                      : newEvent.type === "task_started"
                      ? "working"
                      : newEvent.type === "tool_called"
                      ? "investigating"
                      : newEvent.type === "delegated"
                      ? "communicating"
                      : newEvent.type === "action_completed" || newEvent.type === "task_completed"
                      ? "completed"
                      : newEvent.type === "task_failed"
                      ? "error"
                      : "working",
                },
              };
            }
            return agent;
          })
        );

        if (newEvent.type === "approval_required") {
          setPendingApprovalsCount((c) => c + 1);
          setActionNotice("🚨 Human Approval Required! Check Approvals Center.");
        } else if (newEvent.type === "approval_granted") {
          setPendingApprovalsCount((c) => Math.max(0, c - 1));
          setActionNotice("✓ Action approved by Human Manager.");
        }
      } catch (err) {
        console.error("Failed to parse SSE event:", err);
      }
    });

    es.onerror = () => {
      setIsConnected(false);
    };

    return () => {
      es.close();
    };
  }, []);

  // 3. Trigger Canonical Demo Scenario
  const handleStartDemo = async () => {
    setIsDemoRunning(true);
    setActionNotice("Starting autonomous multi-agent dispute investigation...");
    try {
      await api.post("/api/pixelcrew/demo/start", {
        amount_paise: 2500000, // ₹25,000
        merchant: "CloudTech AWS Mumbai",
        step_delay: 0.8,
      });
      setTimeout(() => setIsDemoRunning(false), 3000);
    } catch (err) {
      console.error("Demo failed to start:", err);
      setIsDemoRunning(false);
      setActionNotice("Error starting demo. Check backend logs.");
    }
  };

  // 4. Reset Floor to Idle
  const handleResetFloor = async () => {
    try {
      await api.post("/api/pixelcrew/reset");
      setActionNotice("PixelCrew floor reset to idle.");
      loadData();
    } catch (err) {
      console.error("Failed to reset:", err);
    }
  };

  const selectedAgent = agents.find((a) => a.id === selectedAgentId) || null;

  return (
    <main id="main" className="flex-1 p-3 md:p-5 space-y-4 max-w-[125rem] mx-auto select-none">
      {/* Top HUD Banner with Pixel Box styling */}
      <div className="flex flex-col md:flex-row md:items-center justify-between gap-3 border-2 border-[#00f0ff] bg-[#070d14] p-3.5 shadow-[4px_4px_0px_#000000,0_0_15px_rgba(0,240,255,0.15)]">
        <div>
          <div className="flex items-center gap-2">
            <span className="text-lg">🏢</span>
            <h1 className="text-sm md:text-base font-bold tracking-tight text-[#e6f8f0]">
              PIXELCREW HQ
            </h1>
            <span className="border border-[#00ff66] bg-[#00ff66]/15 px-2 py-0.5 text-[0.55rem] font-bold text-[#00ff66] pixel-font shadow-[0_0_8px_rgba(0,255,102,0.3)]">
              {isConnected ? "● SSE LIVE" : "○ RECONNECTING"}
            </span>
            <span className="hidden sm:inline border border-[#ff007f] bg-[#ff007f]/15 px-1.5 py-0.5 text-[0.48rem] font-bold text-[#ff007f]">
              PAYTM HACKATHON 2026
            </span>
          </div>
          <p className="mt-1 text-[0.55rem] text-zinc-400 pixel-font leading-relaxed">
            Multi-agent financial floor: <span className="text-[#00f0ff]">Understand → Decide → Delegate → Act → Verify → Escalate</span>
          </p>
        </div>

        {/* Action Controls */}
        <div className="flex flex-wrap items-center gap-2.5">
          {pendingApprovalsCount > 0 && (
            <Link
              href="/approvals"
              className="flex items-center gap-2 border-2 border-black bg-[#ffe600] px-3 py-1.5 text-xs font-bold text-black shadow-[2px_2px_0px_#000] hover:bg-[#ffff33] transition-all pixel-font"
            >
              <span>🚨</span>
              <span>{pendingApprovalsCount} Approval Needed</span>
            </Link>
          )}

          <button
            onClick={handleStartDemo}
            disabled={isDemoRunning}
            className="flex items-center gap-2 border-2 border-[#00ff66] bg-[#00ff66] px-4 py-1.5 text-xs font-bold text-black shadow-[2px_2px_0px_#000000,0_0_10px_rgba(0,255,102,0.4)] hover:bg-[#33ff88] transition-all disabled:opacity-50 pixel-font"
          >
            <span>▶</span>
            <span>{isDemoRunning ? "RUNNING..." : "START DEMO SCENARIO"}</span>
          </button>

          <button
            onClick={handleResetFloor}
            className="border-2 border-zinc-700 bg-zinc-900 px-3 py-1.5 text-xs font-bold text-zinc-300 hover:border-zinc-500 shadow-[2px_2px_0px_#000] pixel-font transition-colors"
          >
            ↺ RESET FLOOR
          </button>
        </div>
      </div>

      {/* Action Notification Alert (if any) */}
      {actionNotice && (
        <div className="flex items-center justify-between border-2 border-[#00f0ff] bg-[#06121a] px-4 py-2 text-xs text-[#00f0ff] shadow-[2px_2px_0px_#000] pixel-font">
          <span>{actionNotice}</span>
          <button onClick={() => setActionNotice(null)} className="text-zinc-400 hover:text-white font-bold ml-2">
            ✕
          </button>
        </div>
      )}

      {/* Main Floor Grid: Office Canvas (Left) + System Roster / Activity (Right) */}
      <div className="grid grid-cols-1 lg:grid-cols-12 gap-5">
        {/* Left: Pixel Office Canvas (8 Cols) */}
        <div className="lg:col-span-8 space-y-4">
          <PixelOfficeCanvas
            agents={agents}
            selectedAgentId={selectedAgentId}
            onSelectAgent={(id) => setSelectedAgentId(id)}
            onTriggerDemo={handleStartDemo}
            isDemoRunning={isDemoRunning}
          />

          {/* Quick Metrics Bar Under Canvas */}
          <div className="grid grid-cols-2 sm:grid-cols-4 gap-3 text-xs">
            <div className="border-2 border-zinc-800 bg-[#090f17] p-3 shadow-[2px_2px_0px_#000]">
              <span className="text-[0.6rem] text-zinc-500 uppercase pixel-font block">Active Team</span>
              <span className="text-base font-bold text-[#e6f8f0] pixel-font">6 Teammates</span>
            </div>
            <div className="border-2 border-zinc-800 bg-[#090f17] p-3 shadow-[2px_2px_0px_#000]">
              <span className="text-[0.6rem] text-zinc-500 uppercase pixel-font block">Autonomous Cap</span>
              <span className="text-base font-bold text-[#00ff66] pixel-font">₹10,000 / op</span>
            </div>
            <div className="border-2 border-zinc-800 bg-[#090f17] p-3 shadow-[2px_2px_0px_#000]">
              <span className="text-[0.6rem] text-zinc-500 uppercase pixel-font block">Ledger Grounding</span>
              <span className="text-base font-bold text-[#00f0ff] pixel-font">Pure Engine</span>
            </div>
            <div className="border-2 border-zinc-800 bg-[#090f17] p-3 shadow-[2px_2px_0px_#000]">
              <span className="text-[0.6rem] text-zinc-500 uppercase pixel-font block">Pending Review</span>
              <span className="text-base font-bold text-[#ffe600] pixel-font">{pendingApprovalsCount} Actions</span>
            </div>
          </div>

          {/* Agent Detail Panel if Selected */}
          {selectedAgent && (
            <AgentDetailPanel
              agent={selectedAgent}
              onClose={() => setSelectedAgentId(null)}
            />
          )}
        </div>

        {/* Right: System Roster & Live Feed Tabs (4 Cols) */}
        <div className="lg:col-span-4 space-y-4">
          {/* Tab Switcher */}
          <div className="flex items-center gap-1 border-b-2 border-zinc-800 pb-1">
            <button
              onClick={() => setActiveRightTab("roster")}
              className={`flex-1 py-1.5 text-xs font-bold pixel-font border-2 transition-all ${
                activeRightTab === "roster"
                  ? "border-[#00ff66] bg-[#00ff66] text-black shadow-[2px_2px_0px_#000]"
                  : "border-zinc-800 bg-zinc-900 text-zinc-400 hover:text-white"
              }`}
            >
              SYSTEM ROSTER
            </button>
            <button
              onClick={() => setActiveRightTab("activity")}
              className={`flex-1 py-1.5 text-xs font-bold pixel-font border-2 transition-all ${
                activeRightTab === "activity"
                  ? "border-[#00f0ff] bg-[#00f0ff] text-black shadow-[2px_2px_0px_#000]"
                  : "border-zinc-800 bg-zinc-900 text-zinc-400 hover:text-white"
              }`}
            >
              LIVE FEED
            </button>
          </div>

          {/* Tab Contents */}
          {activeRightTab === "roster" ? (
            <SystemRoster
              agents={agents}
              selectedAgentId={selectedAgentId}
              onSelectAgent={(id) => setSelectedAgentId(id)}
            />
          ) : (
            <LiveActivityFeed
              events={events}
              isConnected={isConnected}
            />
          )}
        </div>
      </div>
    </main>
  );
}
