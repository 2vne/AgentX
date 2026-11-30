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
  const [selectedAgentId, setSelectedAgentId] = useState<AgentId | null>("negotiation");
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

    // 2. Real-Time Stream Subscription
    const eventStreamUrl = `${API_BASE}/api/pixelcrew/events/stream`;
    const es = new EventSource(eventStreamUrl);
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

        // Update corresponding agent's visual state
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
          setActionNotice("Review required for high-variance transaction.");
        } else if (newEvent.type === "approval_granted") {
          setPendingApprovalsCount((c) => Math.max(0, c - 1));
          setActionNotice("Action confirmed by policy review.");
        }
      } catch (err) {
        console.error("Failed to parse event stream data:", err);
      }
    });

    es.onerror = () => {
      setIsConnected(false);
    };

    return () => {
      es.close();
    };
  }, []);

  // 3. Trigger Canonical Demo Scenario (10 Laptops at ₹40,000 negotiation)
  const handleStartDemo = async () => {
    setIsDemoRunning(true);
    setActionNotice("Starting autonomous multi-agent selling demonstration (10 Laptops @ ₹40,000)...");
    try {
      await api.post("/api/pixelcrew/demo/start", {
        buyer_id: "agent_buyer_techcorp",
        product_name: "Enterprise Laptop Pro",
        quantity: 10,
        offered_unit_paise: 4000000, // ₹40,000
        step_delay: 0.8,
      });
      setTimeout(() => setIsDemoRunning(false), 4500);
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
      setActionNotice("Operations Floor reset to idle.");
      loadData();
    } catch (err) {
      console.error("Failed to reset:", err);
    }
  };

  const selectedAgent = agents.find((a) => a.id === selectedAgentId) || null;

  return (
    <main id="main" className="flex-1 p-3 md:p-5 space-y-4 max-w-[125rem] mx-auto select-none">
      {/* Top HUD Banner */}
      <div className="flex flex-col md:flex-row md:items-center justify-between gap-3 border border-slate-700/80 bg-slate-900 p-4 shadow-md rounded-lg">
        <div>
          <div className="flex items-center gap-2">
            <h1 className="text-sm md:text-base font-semibold tracking-tight text-slate-100">
              OPERATIONS FLOOR
            </h1>
            <span className="border border-emerald-500/30 bg-emerald-500/10 px-2 py-0.5 text-[0.6rem] font-medium text-emerald-400 rounded">
              {isConnected ? "CONNECTED" : "CONNECTING"}
            </span>
            <span className="hidden sm:inline border border-slate-700 bg-slate-800 px-2 py-0.5 text-[0.6rem] font-medium text-slate-300 rounded">
              PIXELCREW VIRTUAL OFFICE
            </span>
          </div>
          <p className="mt-1 text-xs text-slate-400 leading-relaxed">
            Autonomous Selling Team: <span className="text-blue-400">Negotiation</span> (Customer Interaction) • <span className="text-emerald-400">Pricing</span> (Pricing Decisions) • <span className="text-amber-400">Inventory</span> (Stock Management) • <span className="text-red-400">Security</span> (Protection) • <span className="text-purple-400">Analytics</span> (Performance Monitoring)
          </p>
        </div>

        {/* Action Controls */}
        <div className="flex flex-wrap items-center gap-2.5">
          {pendingApprovalsCount > 0 && (
            <Link
              href="/approvals"
              className="flex items-center gap-2 border border-amber-600 bg-amber-500/20 px-3 py-1.5 text-xs font-semibold text-amber-300 rounded hover:bg-amber-500/30 transition-colors"
            >
              <span>{pendingApprovalsCount} Review Needed</span>
            </Link>
          )}

          <button
            onClick={handleStartDemo}
            disabled={isDemoRunning}
            className="flex items-center gap-2 border border-blue-600 bg-blue-600 px-4 py-1.5 text-xs font-semibold text-white rounded hover:bg-blue-500 transition-colors disabled:opacity-50"
          >
            <span>{isDemoRunning ? "RUNNING SIMULATION..." : "DEMO: 10 LAPTOPS INQUIRY"}</span>
          </button>

          <button
            onClick={handleResetFloor}
            className="border border-slate-700 bg-slate-800 px-3 py-1.5 text-xs font-medium text-slate-300 hover:border-slate-600 rounded transition-colors"
          >
            RESET FLOOR
          </button>
        </div>
      </div>

      {/* Action Notification Alert (if any) */}
      {actionNotice && (
        <div className="flex items-center justify-between border border-blue-500/40 bg-blue-950/40 px-4 py-2 text-xs text-blue-300 rounded">
          <span>{actionNotice}</span>
          <button onClick={() => setActionNotice(null)} className="text-slate-400 hover:text-white font-bold ml-2">
            Close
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
            <div className="border border-slate-800 bg-slate-900/90 p-3 rounded-lg shadow-sm">
              <span className="text-[0.62rem] text-slate-400 uppercase block font-medium">Autonomous Workforce</span>
              <span className="text-base font-semibold text-slate-100">5 Specialized Agents</span>
            </div>
            <div className="border border-slate-800 bg-slate-900/90 p-3 rounded-lg shadow-sm">
              <span className="text-[0.62rem] text-slate-400 uppercase block font-medium">Maximum Cutoff</span>
              <span className="text-base font-semibold text-emerald-400">10 Rounds Strict</span>
            </div>
            <div className="border border-slate-800 bg-slate-900/90 p-3 rounded-lg shadow-sm">
              <span className="text-[0.62rem] text-slate-400 uppercase block font-medium">Pricing Grounding</span>
              <span className="text-base font-semibold text-blue-400">Deterministic Engine</span>
            </div>
            <div className="border border-slate-800 bg-slate-900/90 p-3 rounded-lg shadow-sm">
              <span className="text-[0.62rem] text-slate-400 uppercase block font-medium">Adversarial Defense</span>
              <span className="text-base font-semibold text-amber-400">Active Shield</span>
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

        {/* Right: System Roster & Activity Feed Tabs (4 Cols) */}
        <div className="lg:col-span-4 space-y-4">
          {/* Tab Switcher */}
          <div className="flex items-center gap-1 border-b border-slate-800 pb-1">
            <button
              onClick={() => setActiveRightTab("roster")}
              className={`flex-1 py-1.5 text-xs font-semibold rounded-t transition-colors ${
                activeRightTab === "roster"
                  ? "border-b-2 border-blue-500 bg-slate-800/80 text-blue-400 font-medium"
                  : "bg-slate-900/50 text-slate-400 hover:text-slate-200"
              }`}
            >
              SYSTEM ROSTER
            </button>
            <button
              onClick={() => setActiveRightTab("activity")}
              className={`flex-1 py-1.5 text-xs font-semibold rounded-t transition-colors ${
                activeRightTab === "activity"
                  ? "border-b-2 border-blue-500 bg-slate-800/80 text-blue-400 font-medium"
                  : "bg-slate-900/50 text-slate-400 hover:text-slate-200"
              }`}
            >
              ACTIVITY FEED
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
