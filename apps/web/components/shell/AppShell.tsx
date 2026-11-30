"use client";

import React from "react";
import Link from "next/link";
import { usePathname } from "next/navigation";
import { cn } from "@/lib/cn";
import { ThemeToggle } from "./ThemeToggle";

// Skyscraper Floors Definition for Autonomous Commerce Platform
const REAL_BUILDING_FLOORS = [
  {
    floorNum: "CHAL 1",
    name: "ANTICIPATORY COMMERCE",
    sub: "Partial Stream & Early Commit",
    href: "/anticipate",
    isLive: true,
  },
  {
    floorNum: "FLR 09",
    name: "EXECUTIVE GOVERNANCE",
    sub: "Human Approvals & Overrides",
    href: "/approvals",
    badge: "GATE",
  },
  {
    floorNum: "FLR 08",
    name: "SIMULATION LAB",
    sub: "Multi-Agent Benchmark Suite",
    href: "/simulate",
  },
  {
    floorNum: "FLR 07",
    name: "COMMERCE TELEMETRY",
    sub: "Margin & Volume Analytics",
    href: "/analytics",
  },
  {
    floorNum: "FLR 06",
    name: "AUDIT & COMPLIANCE",
    sub: "Traceable Event Ledger",
    href: "/audit",
  },
  {
    floorNum: "FLR 05",
    name: "PRICING & POLICIES",
    sub: "Margin Floors & Discount Caps",
    href: "/policies",
  },
  {
    floorNum: "FLR 04",
    name: "CATALOGUE & STOCK",
    sub: "Verified Inventory Matrix",
    href: "/products",
  },
  {
    floorNum: "FLR 03",
    name: "AGENT PLAYGROUND",
    sub: "Interactive Negotiation Console",
    href: "/playground",
  },
  {
    floorNum: "FLR 02",
    name: "ACTIVE NEGOTIATIONS",
    sub: "Active Machine-to-Machine Deals",
    href: "/negotiations",
    isLive: true,
  },
  {
    floorNum: "FLR 01",
    name: "OPERATIONS FLOOR",
    sub: "PixelCrew Visual Office",
    href: "/office",
  },
  {
    floorNum: "LOBBY",
    name: "OVERVIEW COMMAND",
    sub: "Autonomous Seller Ops Hub",
    href: "/",
  },
];

export function AppShell({ children }: { children: React.ReactNode }) {
  const pathname = usePathname();

  // Active floor lookup
  const activeFloor = REAL_BUILDING_FLOORS.find((f) =>
    f.href === "/" ? pathname === "/" : pathname.startsWith(f.href)
  ) || REAL_BUILDING_FLOORS[7]; // Default to FLR 01

  return (
    <div className="min-h-dvh select-none bg-[#05080e]">
      {/* Skip to main content for accessibility */}
      <a
        href="#main"
        className={cn(
          "sr-only focus:not-sr-only focus:fixed focus:left-4 focus:top-4 focus:z-[60]",
          "focus:border-2 focus:border-[#00f0ff] focus:bg-[#070d14] focus:px-4 focus:py-2 focus:text-xs focus:text-[#00f0ff] focus:pixel-font",
        )}
      >
        Skip to main content
      </a>

      <div className="mx-auto flex min-h-dvh w-full max-w-[125rem] flex-col lg:flex-row">
        {/* REAL-LIFE SKYSCRAPER BUILDING SIDEBAR */}
        <header className="lg:sticky lg:top-0 lg:h-dvh lg:w-84 lg:shrink-0 lg:p-3">
          <div
            className={cn(
              "flex h-full flex-col justify-between border-4 border-[#1e293b] bg-[#070b12] relative overflow-hidden",
              "shadow-[6px_6px_0px_#000000,0_0_20px_rgba(0,0,0,0.8)]",
            )}
            style={{
              backgroundImage:
                "linear-gradient(90deg, rgba(255,255,255,0.02) 1px, transparent 1px), linear-gradient(0deg, rgba(255,255,255,0.02) 1px, transparent 1px)",
              backgroundSize: "16px 16px",
            }}
          >
            {/* 1. ROOFTOP SECTION: Antenna, Night Sky, and Single Mounted Billboard */}
            <div className="border-b-4 border-[#1e293b] bg-[#04070d] p-3 text-center relative">
              {/* Antenna Mast with Warning Beacon */}
              <div className="flex items-center justify-center gap-1 mb-1.5">
                <div className="h-4 w-0.5 bg-zinc-600 relative">
                  <span className="absolute -top-0.5 -left-0.5 h-1.5 w-1.5 rounded-full bg-red-500" />
                </div>
                <div className="h-2 w-0.5 bg-zinc-700 ml-4" />
                <div className="h-3 w-0.5 bg-zinc-700 mr-4" />
              </div>

              {/* Metal Scaffolding Trusses holding the Board */}
              <div className="flex justify-between px-6 text-zinc-600 text-[0.45rem] font-mono select-none">
                <span>/|\</span>
                <span>/|\</span>
                <span>/|\</span>
              </div>

              {/* SINGLE ROOFTOP BILLBOARD: "PixelCrew" */}
              <Link href="/" className="block group mt-0.5">
                <div className="border border-slate-700 bg-slate-900 px-4 py-2 shadow-md rounded group-hover:border-blue-500 transition-all">
                  <h1 className="text-base font-bold tracking-wider text-slate-100 group-hover:text-blue-400 transition-colors">
                    PixelCrew
                  </h1>
                  <span className="block text-[0.45rem] font-mono tracking-widest text-slate-400 uppercase">
                    Autonomous AI Operations
                  </span>
                </div>
              </Link>

              {/* Roof Cornice Stone Ledge */}
              <div className="mt-2 h-2 w-full bg-[#1e293b] border-y border-[#334155] flex items-center justify-around px-1">
                {[0, 1, 2, 3, 4, 5, 6, 7, 8, 9, 10].map((i) => (
                  <span key={i} className="h-1 w-1 bg-zinc-600" />
                ))}
              </div>
            </div>

            {/* 2. ELEVATOR SHAFT STATUS LINE */}
            <div className="border-b-2 border-zinc-800 bg-[#060a12] px-3 py-1 flex items-center justify-between text-[0.48rem] font-bold text-zinc-400">
              <span className="flex items-center gap-1.5">
                <span className="h-1.5 w-1.5 bg-blue-400 rounded-full" />
                <span>ELEVATOR:</span>
              </span>
              <span className="text-slate-300">
                CAB AT {activeFloor.floorNum}
              </span>
            </div>

            {/* 3. SKYSCRAPER FLOORS (Fills the entire building height) */}
            <nav aria-label="Building Floors" className="flex-1 flex flex-col justify-between overflow-y-auto divide-y divide-zinc-900">
              {REAL_BUILDING_FLOORS.map((floor, idx) => {
                const active =
                  floor.href === "/"
                    ? pathname === "/"
                    : pathname.startsWith(floor.href);

                // Realistic window illumination: active floor is fully lit, others have occasional evening lights
                const isWindowLit1 = active || idx % 2 === 0;
                const isWindowLit2 = active || idx === 1 || idx === 4;
                const isWindowLit3 = active || idx === 3 || idx === 6;
                const isWindowLit4 = active || idx % 3 === 0;

                return (
                  <Link
                    key={floor.href}
                    href={floor.href}
                    aria-current={active ? "page" : undefined}
                    className={cn(
                      "flex-1 flex flex-col justify-center px-3 py-1.5 transition-all group relative border-l-4",
                      active
                        ? "border-l-blue-500 bg-blue-500/10 text-white"
                        : "border-l-zinc-800 bg-[#070c14] text-zinc-400 hover:border-l-blue-400 hover:bg-slate-800/40 hover:text-zinc-200"
                    )}
                  >
                    {/* Upper row: Floor designation + Status indicator */}
                    <div className="flex items-center justify-between mb-0.5 text-[0.52rem] font-bold">
                      <div className="flex items-center gap-2">
                        <span
                          className={cn(
                            "px-1 py-0.2 border text-[0.46rem]",
                            active
                              ? "border-blue-500 bg-blue-600 text-white font-bold"
                              : "border-zinc-700 bg-zinc-900 text-zinc-300"
                          )}
                        >
                          {floor.floorNum}
                        </span>
                        <span className="tracking-tight text-[0.5rem] text-zinc-200 group-hover:text-white">
                          {floor.name}
                        </span>
                      </div>

                      {floor.isLive && (
                        <span className="border border-emerald-500/40 bg-emerald-500/10 px-1 py-0.2 text-[0.42rem] font-bold text-emerald-400 rounded">
                          ACTIVE
                        </span>
                      )}
                    </div>

                    {/* Lower row: Architectural office windows (real skyscraper facade) */}
                    <div className="flex items-center justify-between mt-0.5">
                      <span className="text-[0.42rem] text-zinc-500 truncate max-w-[130px]">
                        {floor.sub}
                      </span>

                      {/* Row of office windows on this floor */}
                      <div className="flex items-center gap-1">
                        <span
                          className={cn(
                            "h-2.5 w-2 border border-black",
                            isWindowLit1
                              ? active
                                ? "bg-blue-400"
                                : "bg-slate-400"
                              : "bg-[#0f172a]"
                          )}
                        />
                        <span
                          className={cn(
                            "h-2.5 w-2 border border-black",
                            isWindowLit2
                              ? active
                                ? "bg-blue-400"
                                : "bg-slate-400"
                              : "bg-[#0f172a]"
                          )}
                        />
                        <span
                          className={cn(
                            "h-2.5 w-2 border border-black",
                            isWindowLit3
                              ? active
                                ? "bg-blue-400"
                                : "bg-[#0f172a]"
                              : "bg-[#0f172a]"
                          )}
                        />
                        <span
                          className={cn(
                            "h-2.5 w-2 border border-black",
                            isWindowLit4
                              ? active
                                ? "bg-blue-400"
                                : "bg-slate-400"
                              : "bg-[#0f172a]"
                          )}
                        />
                      </div>
                    </div>
                  </Link>
                );
              })}
            </nav>

            {/* 4. GROUND LEVEL: Building Lobby Entrance Doors & Sidewalk Steps */}
            <div className="border-t-4 border-[#1e293b] bg-[#05080e] p-2.5 text-center relative">
              {/* Glass Revolving Entrance Canopy */}
              <div className="border-2 border-zinc-700 bg-zinc-900 py-1 px-3 mb-1.5 flex items-center justify-between text-[0.45rem] font-bold text-zinc-300">
                <span className="text-zinc-500">ENTRY</span>
                <span>[ GLASS DOORS ]</span>
                <span className="text-zinc-500">EXIT</span>
              </div>

              {/* Concrete Entrance Steps & Foundation Sidewalk */}
              <div className="flex items-center justify-between text-[0.45rem] text-zinc-500 border-t border-zinc-800 pt-1">
                <span>STREET LEVEL</span>
                <ThemeToggle />
                <Link
                  href="/accessibility"
                  className="hover:text-[#00f0ff] underline text-[0.42rem]"
                >
                  INFO
                </Link>
              </div>
            </div>
          </div>
        </header>

        {/* Main Content Viewport */}
        <main id="main" tabIndex={-1} className="flex-1 px-3 py-4 sm:px-5 lg:py-6 overflow-x-hidden">
          {children}
        </main>
      </div>
    </div>
  );
}
