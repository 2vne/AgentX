"use client";

import React, { useEffect, useState } from "react";
import { api } from "@/lib/api";
import { cn } from "@/lib/cn";
import { PixelAvatar, AgentId } from "@/components/pixelcrew/PixelCharacter";

interface TaskEventRecord {
  id: string;
  timestamp: string;
  agent_id: string;
  type: string;
  message: string;
  speech_bubble?: string | null;
  metadata?: Record<string, unknown>;
}

interface TaskItem {
  id: string;
  workflow_id: string;
  title: string;
  description: string;
  assigned_agent: string;
  source_agent: string;
  priority: "low" | "medium" | "high" | "urgent";
  status: "new" | "in_progress" | "waiting_approval" | "completed" | "failed" | "escalated" | "taken_over";
  current_step: string;
  context: Record<string, unknown>;
  result: Record<string, unknown>;
  error?: string | null;
  retry_count: number;
  max_retries: number;
  created_at: string;
  updated_at: string;
  completed_at?: string | null;
}

export default function TasksPage() {
  const [tasks, setTasks] = useState<TaskItem[]>([]);
  const [selectedTask, setSelectedTask] = useState<TaskItem | null>(null);
  const [taskEvents, setTaskEvents] = useState<TaskEventRecord[]>([]);
  const [isCreateModalOpen, setIsCreateModalOpen] = useState(false);
  const [isLoading, setIsLoading] = useState(true);
  const [filterAgent, setFilterAgent] = useState<string>("all");

  // New task form state
  const [newTitle, setNewTitle] = useState("");
  const [newDescription, setNewDescription] = useState("");
  const [newAgent, setNewAgent] = useState("support");
  const [newPriority, setNewPriority] = useState("medium");

  const loadTasks = async () => {
    setIsLoading(true);
    try {
      const res = await api.get<{ tasks: TaskItem[] }>("/api/pixelcrew/tasks");
      setTasks(res.tasks);
    } catch (err) {
      console.error("Failed to load tasks:", err);
    } finally {
      setIsLoading(false);
    }
  };

  useEffect(() => {
    loadTasks();
  }, []);

  const handleSelectTask = async (task: TaskItem) => {
    setSelectedTask(task);
    try {
      const res = await api.get<{ events: TaskEventRecord[] }>(`/api/pixelcrew/tasks/${task.id}`);
      setTaskEvents(res.events || []);
    } catch (err) {
      console.error("Failed to load task events:", err);
    }
  };

  const handleCreateTask = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!newTitle.trim()) return;

    try {
      await api.post("/api/pixelcrew/tasks", {
        title: newTitle,
        description: newDescription,
        assigned_agent: newAgent,
        priority: newPriority,
      });
      setIsCreateModalOpen(false);
      setNewTitle("");
      setNewDescription("");
      loadTasks();
    } catch (err) {
      console.error("Failed to create task:", err);
    }
  };

  const handleTakeover = async (taskId: string) => {
    try {
      await api.post(`/api/pixelcrew/tasks/${taskId}/takeover`, {
        reason: "Manager intervention from Task Board",
      });
      loadTasks();
      if (selectedTask?.id === taskId) {
        handleSelectTask({ ...selectedTask, status: "taken_over", assigned_agent: "security" });
      }
    } catch (err) {
      console.error("Takeover failed:", err);
    }
  };

  const handleRetry = async (taskId: string) => {
    try {
      await api.post(`/api/pixelcrew/tasks/${taskId}/retry`);
      loadTasks();
    } catch (err) {
      console.error("Retry failed:", err);
    }
  };

  const filteredTasks = tasks.filter((t) => {
    if (filterAgent !== "all" && t.assigned_agent !== filterAgent) return false;
    return true;
  });

  const columns = [
    { id: "new", title: "NEW", status: ["new"], color: "border-blue-500/50 bg-blue-950/10" },
    { id: "in_progress", title: "IN PROGRESS", status: ["in_progress"], color: "border-amber-500/50 bg-amber-950/10" },
    { id: "waiting_approval", title: "WAITING APPROVAL", status: ["waiting_approval"], color: "border-purple-500/50 bg-purple-950/10" },
    { id: "completed", title: "COMPLETED", status: ["completed", "taken_over"], color: "border-emerald-500/50 bg-emerald-950/10" },
  ];

  const getPriorityBadge = (priority: string) => {
    switch (priority) {
      case "urgent":
        return "bg-red-500/20 text-red-400 border-red-500/40";
      case "high":
        return "bg-amber-500/20 text-amber-400 border-amber-500/40";
      case "medium":
        return "bg-blue-500/20 text-blue-400 border-blue-500/40";
      default:
        return "bg-zinc-500/20 text-zinc-400 border-zinc-500/40";
    }
  };

  const getAgentColor = (agentId: string) => {
    switch (agentId) {
      case "negotiation": return "#3b82f6";
      case "pricing": return "#10b981";
      case "inventory": return "#f59e0b";
      case "security": return "#ef4444";
      case "analytics": return "#8b5cf6";
      default: return "#71717a";
    }
  };

  return (
    <main id="main" className="flex-1 p-4 md:p-8 space-y-6 max-w-[115rem] mx-auto">
      {/* Top Header */}
      <div className="flex flex-col md:flex-row md:items-center justify-between gap-4 rounded-2xl border border-[var(--glass-border)] bg-[var(--glass)] p-5 backdrop-blur-[var(--glass-blur)] shadow-lg">
        <div>
          <div className="flex items-center gap-2.5">
            <span className="rounded bg-blue-500/20 border border-blue-500/40 px-2 py-0.5 text-xs font-bold text-blue-400 font-mono">
              BOARD
            </span>
            <h1 className="font-[family-name:var(--font-display)] text-2xl font-bold tracking-tight text-[var(--fg)]">
              Workflow & Task Board
            </h1>
            <span className="rounded-full bg-[var(--primary-soft)] border border-[var(--glass-border)] px-2.5 py-0.5 text-xs font-semibold text-[var(--fg)] pixel-font">
              {tasks.length} Total Tasks
            </span>
          </div>
          <p className="mt-1 text-xs text-[var(--fg-muted)]">
            Trace autonomous delegation, human escalations, and verify outcomes across the AI team.
          </p>
        </div>

        {/* Controls */}
        <div className="flex flex-wrap items-center gap-2.5">
          <select
            value={filterAgent}
            onChange={(e) => setFilterAgent(e.target.value)}
            className="rounded-xl border border-zinc-700 bg-zinc-900 px-3 py-2 text-xs font-semibold text-zinc-200 pixel-font"
          >
            <option value="all">All Agents</option>
            <option value="support">Support Agent</option>
            <option value="finance">Finance Agent</option>
            <option value="risk">Risk Agent</option>
            <option value="operations">Operations Agent</option>
            <option value="sales">Sales Agent</option>
            <option value="human_manager">Human Manager</option>
          </select>

          <button
            onClick={() => setIsCreateModalOpen(true)}
            className="flex items-center gap-1.5 rounded-xl bg-[var(--primary)] px-4 py-2 text-xs font-bold text-[var(--primary-fg)] shadow hover:opacity-90 transition-opacity pixel-font"
          >
            <span>+</span>
            <span>NEW TASK</span>
          </button>

          <button
            onClick={loadTasks}
            className="rounded-xl border border-zinc-700 bg-zinc-800/80 px-3 py-2 text-xs font-semibold text-zinc-300 hover:bg-zinc-700 transition-colors pixel-font"
          >
            ↺ REFRESH
          </button>
        </div>
      </div>

      {/* Task Columns Grid */}
      {isLoading && tasks.length === 0 ? (
        <div className="py-20 text-center text-sm text-zinc-400 pixel-font">
          Loading tasks from AI agents...
        </div>
      ) : (
        <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-5">
        {columns.map((col) => {
          const colTasks = filteredTasks.filter((t) => col.status.includes(t.status));

          return (
            <div
              key={col.id}
              className={cn(
                "rounded-2xl border-2 p-4 flex flex-col min-h-[520px] transition-all",
                col.color
              )}
            >
              {/* Column Header */}
              <div className="flex items-center justify-between border-b border-zinc-800/80 pb-3 mb-3">
                <span className="font-bold text-xs uppercase tracking-wider pixel-font text-zinc-200">
                  {col.title}
                </span>
                <span className="rounded-full bg-zinc-800 px-2 py-0.5 text-[0.65rem] font-bold text-zinc-300 pixel-font">
                  {colTasks.length}
                </span>
              </div>

              {/* Tasks Cards */}
              <div className="space-y-3 flex-1 overflow-y-auto pr-1">
                {colTasks.length === 0 ? (
                  <div className="py-12 text-center text-xs text-zinc-500 pixel-font">
                    No tasks in {col.title.toLowerCase()}
                  </div>
                ) : (
                  colTasks.map((task) => (
                    <div
                      key={task.id}
                      onClick={() => handleSelectTask(task)}
                      className={cn(
                        "rounded-xl border border-zinc-800 bg-zinc-900/90 p-3.5 shadow-md cursor-pointer hover:border-zinc-500 hover:scale-[1.01] transition-all",
                        selectedTask?.id === task.id && "ring-2 ring-emerald-500"
                      )}
                    >
                      {/* Priority & Agent Tag */}
                      <div className="flex items-center justify-between gap-1 mb-2">
                        <span
                          className={cn(
                            "rounded border px-1.5 py-0.2 text-[0.55rem] font-bold uppercase tracking-wider pixel-font",
                            getPriorityBadge(task.priority)
                          )}
                        >
                          {task.priority}
                        </span>

                        <div className="flex items-center gap-1.5">
                          <div
                            className="h-5 w-5 rounded border p-0.5 bg-zinc-950"
                            style={{ borderColor: getAgentColor(task.assigned_agent) }}
                          >
                            <PixelAvatar
                              agentId={task.assigned_agent as AgentId}
                              color={getAgentColor(task.assigned_agent)}
                            />
                          </div>
                          <span className="text-[0.65rem] font-semibold text-zinc-300 capitalize">
                            {task.assigned_agent.replace("_", " ")}
                          </span>
                        </div>
                      </div>

                      {/* Title & Desc */}
                      <h4 className="font-bold text-xs text-zinc-100 leading-snug">
                        {task.title}
                      </h4>
                      <p className="mt-1 text-[0.7rem] text-zinc-400 line-clamp-2 leading-relaxed">
                        {task.description}
                      </p>

                      {/* Current Step */}
                      {task.current_step && (
                        <div className="mt-2.5 rounded bg-zinc-950/70 p-1.5 text-[0.65rem] text-emerald-400 pixel-font flex items-center gap-1.5">
                          <span className="font-mono text-emerald-500 font-bold">&gt;</span>
                          <span className="truncate">{task.current_step}</span>
                        </div>
                      )}

                      {/* Card Footer */}
                      <div className="mt-3 pt-2 border-t border-zinc-800/80 flex items-center justify-between text-[0.6rem] text-zinc-500 pixel-font">
                        <span>ID: {task.id.slice(0, 10)}</span>
                        <span>{new Date(task.created_at).toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' })}</span>
                      </div>
                    </div>
                  ))
                )}
              </div>
            </div>
          );
        })}
      </div>
      )}

      {/* Task Detail Inspector Modal */}
      {selectedTask && (
        <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/75 p-4 backdrop-blur-sm">
          <div className="w-full max-w-2xl rounded-2xl border-2 border-zinc-800 bg-[#121a17] p-6 shadow-2xl max-h-[90vh] overflow-y-auto">
            {/* Header */}
            <div className="flex items-start justify-between border-b border-zinc-800 pb-4">
              <div>
                <div className="flex items-center gap-2 mb-1">
                  <span
                    className={cn(
                      "rounded border px-2 py-0.5 text-[0.6rem] font-bold uppercase tracking-wider pixel-font",
                      getPriorityBadge(selectedTask.priority)
                    )}
                  >
                    {selectedTask.priority}
                  </span>
                  <span className="text-xs text-zinc-400 pixel-font">
                    TASK #{selectedTask.id} • WORKFLOW #{selectedTask.workflow_id}
                  </span>
                </div>
                <h3 className="font-bold text-lg text-zinc-100">{selectedTask.title}</h3>
              </div>
              <button
                onClick={() => setSelectedTask(null)}
                className="rounded p-1 text-zinc-400 hover:bg-zinc-800 hover:text-zinc-100 font-mono text-xs"
              >
                Close
              </button>
            </div>

            {/* Description & Context */}
            <div className="mt-4 space-y-3">
              <div>
                <span className="text-[0.65rem] font-bold uppercase text-zinc-500 pixel-font block mb-1">
                  DESCRIPTION:
                </span>
                <p className="text-xs text-zinc-300 leading-relaxed bg-zinc-900/60 p-3 rounded-lg border border-zinc-800">
                  {selectedTask.description}
                </p>
              </div>

              {/* Status and Current Step */}
              <div className="grid grid-cols-2 gap-3 text-xs">
                <div className="rounded-lg border border-zinc-800 bg-zinc-900/60 p-3">
                  <span className="text-[0.65rem] uppercase text-zinc-500 pixel-font block">CURRENT STATUS</span>
                  <span className="font-bold text-emerald-400 capitalize">{selectedTask.status.replace("_", " ")}</span>
                </div>
                <div className="rounded-lg border border-zinc-800 bg-zinc-900/60 p-3">
                  <span className="text-[0.65rem] uppercase text-zinc-500 pixel-font block">ASSIGNED AGENT</span>
                  <span className="font-bold text-zinc-200 capitalize">{selectedTask.assigned_agent.replace("_", " ")}</span>
                </div>
              </div>

              {/* Current Step */}
              {selectedTask.current_step && (
                <div className="rounded-lg border border-zinc-800 bg-zinc-900/80 p-3">
                  <span className="text-[0.65rem] uppercase text-zinc-500 pixel-font block mb-1">CURRENT STEP</span>
                  <p className="text-xs text-emerald-300 pixel-font">{selectedTask.current_step}</p>
                </div>
              )}

              {/* Audit Event Trail */}
              <div>
                <span className="text-[0.65rem] font-bold uppercase text-zinc-500 pixel-font block mb-2">
                  WORKFLOW AUDIT TRAIL ({taskEvents.length} EVENTS):
                </span>
                <div className="space-y-2 max-h-48 overflow-y-auto pr-1">
                  {taskEvents.map((evt) => (
                    <div key={evt.id} className="rounded bg-zinc-900/90 p-2 text-xs border border-zinc-800 flex items-start gap-2">
                      <span className="text-emerald-400 font-mono text-[0.65rem] font-bold">OK</span>
                      <div className="flex-1">
                        <p className="text-zinc-200 leading-snug">{evt.message}</p>
                        <span className="text-[0.6rem] text-zinc-500 pixel-font">
                          {new Date(evt.timestamp).toLocaleTimeString()} by {evt.agent_id}
                        </span>
                      </div>
                    </div>
                  ))}
                </div>
              </div>
            </div>

            {/* Actions Bar */}
            <div className="mt-6 flex flex-wrap gap-2 pt-4 border-t border-zinc-800">
              {selectedTask.status !== "completed" && selectedTask.status !== "taken_over" && (
                <button
                  onClick={() => handleTakeover(selectedTask.id)}
                  className="rounded-lg bg-amber-600 px-4 py-2 text-xs font-bold text-white hover:bg-amber-500 pixel-font"
                >
                  TAKE OVER TASK
                </button>
              )}

              {selectedTask.status === "failed" && selectedTask.retry_count < selectedTask.max_retries && (
                <button
                  onClick={() => handleRetry(selectedTask.id)}
                  className="rounded-lg bg-blue-600 px-4 py-2 text-xs font-bold text-white hover:bg-blue-500 pixel-font"
                >
                  SAFE RETRY ({selectedTask.retry_count}/{selectedTask.max_retries})
                </button>
              )}

              <button
                onClick={() => setSelectedTask(null)}
                className="ml-auto rounded-lg border border-zinc-700 bg-zinc-800 px-4 py-2 text-xs font-semibold text-zinc-300 hover:bg-zinc-700"
              >
                Close
              </button>
            </div>
          </div>
        </div>
      )}

      {/* New Task Creation Modal */}
      {isCreateModalOpen && (
        <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/75 p-4 backdrop-blur-sm">
          <form onSubmit={handleCreateTask} className="w-full max-w-lg rounded-2xl border-2 border-zinc-800 bg-[#121a17] p-6 shadow-2xl">
            <h3 className="font-bold text-lg text-zinc-100 mb-4 border-b border-zinc-800 pb-3">
              Assign Task to AI Teammate
            </h3>

            <div className="space-y-4 text-xs">
              <div>
                <label className="block text-[0.65rem] font-bold uppercase text-zinc-400 pixel-font mb-1">
                  TASK TITLE
                </label>
                <input
                  type="text"
                  required
                  placeholder="e.g. Audit Q3 vendor subscription spikes"
                  value={newTitle}
                  onChange={(e) => setNewTitle(e.target.value)}
                  className="w-full rounded-lg border border-zinc-700 bg-zinc-900 px-3 py-2 text-zinc-100 placeholder-zinc-500 focus:outline-none focus:ring-1 focus:ring-emerald-500"
                />
              </div>

              <div>
                <label className="block text-[0.65rem] font-bold uppercase text-zinc-400 pixel-font mb-1">
                  DESCRIPTION & INSTRUCTIONS
                </label>
                <textarea
                  rows={3}
                  placeholder="Provide context, customer details, or transaction IDs..."
                  value={newDescription}
                  onChange={(e) => setNewDescription(e.target.value)}
                  className="w-full rounded-lg border border-zinc-700 bg-zinc-900 px-3 py-2 text-zinc-100 placeholder-zinc-500 focus:outline-none focus:ring-1 focus:ring-emerald-500"
                />
              </div>

              <div className="grid grid-cols-2 gap-3">
                <div>
                  <label className="block text-[0.65rem] font-bold uppercase text-zinc-400 pixel-font mb-1">
                    ASSIGNED AGENT
                  </label>
                  <select
                    value={newAgent}
                    onChange={(e) => setNewAgent(e.target.value)}
                    className="w-full rounded-lg border border-zinc-700 bg-zinc-900 px-3 py-2 text-zinc-100 pixel-font"
                  >
                    <option value="support">Support Agent</option>
                    <option value="finance">Finance Agent</option>
                    <option value="risk">Risk Agent</option>
                    <option value="operations">Operations Agent</option>
                    <option value="sales">Sales Agent</option>
                  </select>
                </div>

                <div>
                  <label className="block text-[0.65rem] font-bold uppercase text-zinc-400 pixel-font mb-1">
                    PRIORITY
                  </label>
                  <select
                    value={newPriority}
                    onChange={(e) => setNewPriority(e.target.value)}
                    className="w-full rounded-lg border border-zinc-700 bg-zinc-900 px-3 py-2 text-zinc-100 pixel-font"
                  >
                    <option value="low">Low</option>
                    <option value="medium">Medium</option>
                    <option value="high">High</option>
                    <option value="urgent">Urgent</option>
                  </select>
                </div>
              </div>
            </div>

            <div className="mt-6 flex justify-end gap-2 border-t border-zinc-800 pt-4">
              <button
                type="button"
                onClick={() => setIsCreateModalOpen(false)}
                className="rounded-lg border border-zinc-700 bg-zinc-800 px-4 py-2 text-xs font-semibold text-zinc-300 hover:bg-zinc-700"
              >
                Cancel
              </button>
              <button
                type="submit"
                className="rounded-lg bg-[var(--primary)] px-4 py-2 text-xs font-bold text-[var(--primary-fg)] hover:opacity-90 pixel-font"
              >
                CREATE & ASSIGN
              </button>
            </div>
          </form>
        </div>
      )}
    </main>
  );
}
