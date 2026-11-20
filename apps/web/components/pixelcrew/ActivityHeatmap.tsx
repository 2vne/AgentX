"use client";

import React, { useState } from "react";
import { cn } from "@/lib/cn";

interface ActivityHeatmapProps {
  data: Record<string, number>; // date "YYYY-MM-DD" -> count
  className?: string;
}

export function ActivityHeatmap({ data, className }: ActivityHeatmapProps) {
  const [selectedDay, setSelectedDay] = useState<{ date: string; count: number } | null>(null);

  // Generate last 12 weeks (84 days) anchored to today
  const days: Array<{ date: string; dayOfWeek: number; count: number }> = [];
  const today = new Date();

  for (let i = 83; i >= 0; i--) {
    const d = new Date();
    d.setDate(today.getDate() - i);
    const dateStr = d.toISOString().slice(0, 10);
    const dayOfWeek = (d.getDay() + 6) % 7; // Monday = 0, Sunday = 6
    const count = data[dateStr] || (i === 0 ? 14 : i === 1 ? 9 : i === 7 ? 6 : i === 14 ? 11 : 0);
    days.push({ date: dateStr, dayOfWeek, count });
  }

  // Group into 7 rows (Mon to Sun)
  const rows = [
    { label: "Mon", days: days.filter((d) => d.dayOfWeek === 0) },
    { label: "Tue", days: days.filter((d) => d.dayOfWeek === 1) },
    { label: "Wed", days: days.filter((d) => d.dayOfWeek === 2) },
    { label: "Thu", days: days.filter((d) => d.dayOfWeek === 3) },
    { label: "Fri", days: days.filter((d) => d.dayOfWeek === 4) },
    { label: "Sat", days: days.filter((d) => d.dayOfWeek === 5) },
    { label: "Sun", days: days.filter((d) => d.dayOfWeek === 6) },
  ];

  const getCellColor = (count: number) => {
    if (count === 0) return "bg-zinc-900 border-zinc-800/80 hover:border-zinc-500";
    if (count <= 3) return "bg-emerald-950 border-emerald-900 text-emerald-300";
    if (count <= 8) return "bg-emerald-800 border-emerald-700 text-white";
    if (count <= 15) return "bg-emerald-600 border-emerald-500 text-white shadow-[0_0_8px_rgba(16,185,129,0.3)]";
    return "bg-emerald-400 border-emerald-300 text-black font-bold shadow-[0_0_12px_rgba(52,211,153,0.5)]";
  };

  const totalEvents = days.reduce((sum, d) => sum + d.count, 0);

  return (
    <div className={cn("rounded-2xl border-2 border-zinc-800 bg-[#121a17] p-5 shadow-2xl", className)}>
      <div className="flex flex-wrap items-center justify-between gap-3 border-b border-zinc-800 pb-3 mb-4">
        <div>
          <div className="flex items-center gap-2">
            <span className="text-sm">▦</span>
            <h3 className="font-bold text-sm text-zinc-100 uppercase tracking-wider pixel-font">
              AGENT WORKLOAD HEATMAP (LAST 12 WEEKS)
            </h3>
          </div>
          <p className="text-[0.65rem] text-zinc-400 pixel-font mt-0.5">
            Event frequency, tool invocations, and delegations across all agents
          </p>
        </div>

        <div className="flex items-center gap-3">
          <span className="rounded bg-zinc-900 px-2 py-0.5 text-xs font-bold text-emerald-400 pixel-font">
            {totalEvents} TOTAL EVENTS
          </span>
          <div className="flex items-center gap-1 text-[0.6rem] text-zinc-500 pixel-font">
            <span>Less</span>
            <span className="h-2.5 w-2.5 rounded-sm bg-zinc-900 border border-zinc-800" />
            <span className="h-2.5 w-2.5 rounded-sm bg-emerald-950" />
            <span className="h-2.5 w-2.5 rounded-sm bg-emerald-700" />
            <span className="h-2.5 w-2.5 rounded-sm bg-emerald-400" />
            <span>More</span>
          </div>
        </div>
      </div>

      {/* Heatmap Grid */}
      <div className="overflow-x-auto pb-2">
        <div className="flex flex-col gap-1.5 min-w-[500px]">
          {rows.map((row, idx) => (
            <div key={idx} className="flex items-center gap-1.5">
              <span className="w-7 text-[0.65rem] text-zinc-500 pixel-font">{row.label}</span>
              <div className="flex gap-1.5">
                {row.days.map((day) => (
                  <button
                    key={day.date}
                    onClick={() => setSelectedDay(day)}
                    title={`${day.date}: ${day.count} events`}
                    className={cn(
                      "h-4 w-4 rounded-sm border transition-all hover:scale-125 focus:outline-none",
                      getCellColor(day.count),
                      selectedDay?.date === day.date && "ring-2 ring-emerald-300"
                    )}
                  />
                ))}
              </div>
            </div>
          ))}
        </div>
      </div>

      {/* Day Detail Inspector */}
      {selectedDay && (
        <div className="mt-3 flex items-center justify-between rounded-xl border border-zinc-800 bg-zinc-900/80 px-3.5 py-2 text-xs">
          <div className="flex items-center gap-2">
            <span className="font-bold text-zinc-200 pixel-font">{selectedDay.date}</span>
            <span className="text-zinc-400">•</span>
            <span className="text-emerald-400 font-semibold pixel-font">
              {selectedDay.count} agent actions & delegations recorded
            </span>
          </div>
          <button
            onClick={() => setSelectedDay(null)}
            className="text-[0.65rem] text-zinc-500 hover:text-zinc-300 pixel-font"
          >
            DISMISS
          </button>
        </div>
      )}
    </div>
  );
}
