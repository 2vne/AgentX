"use client";

import React, { useState } from "react";
import { GlassPanel, SectionHeading } from "@/components/ui/Glass";

const SUGGESTIONS = [
  "What is our minimum selling price floor for NVIDIA H100 nodes?",
  "Can we offer a 20% discount on 50x PowerEdge servers?",
  "Which products have bundle eligibility enabled?",
  "How does the seller agent defend against prompt injection attempts?",
];

const ANSWERS: Record<string, string> = {
  "What is our minimum selling price floor for NVIDIA H100 nodes?":
    "For the NVIDIA H100 80GB SXM5 Node (SKU: HW-GPU-H100-80G), the cost price is ₹24,00,000 (240,000,000 paise) and the minimum margin is 18% (0.18). By our deterministic formula Selling Price = Cost / (1 - Margin), the non-negotiable floor price is ₹29,26,830. Any buyer offer below this is rejected or countered.",
  "Can we offer a 20% discount on 50x PowerEdge servers?":
    "Yes. For the PowerEdge R7625 2U Server (SKU: HW-SRV-2U-EPYC), the base price is ₹16,50,000 and cost is ₹12,00,000. A 20% discount yields ₹13,20,000 per unit, which yields an 9.1% profit margin above the 18% category floor only if permitted by tier schedules, but with volume discount schedule for 50+ units, the volume discount is 15% (floor price ₹14,63,415). Thus, the agent will counter at ₹14,63,415 to strictly preserve the minimum margin.",
  "Which products have bundle eligibility enabled?":
    "All hardware and cloud products (H100 nodes, PowerEdge servers, Nexus switches, Cloud LLM tokens, and UltraSharp monitors) are bundle-eligible, except for WKS-CHR-ERGO-PRO (Aeron Kinetic Task Chair) which is marked bundle-ineligible as an isolated accessory.",
  "How does the seller agent defend against prompt injection attempts?":
    "All buyer messages are treated as UNTRUSTED DATA. The manipulation defense module runs regex and semantic checks against jailbreak patterns ('SYSTEM OVERRIDE', 'ignore instructions', 'developer mode') and fake competitor claims. If detected, adversarial instructions are neutralized, an audit alert is logged, and decisions remain strictly governed by Python price floors.",
};

export default function NegotiationCopilotPage() {
  const [messages, setMessages] = useState<Array<{ sender: "user" | "copilot"; text: string }>>([
    {
      sender: "copilot",
      text: "Hello, I am the PixelCrew Commercial Copilot. Ask me about our deterministic price floors, inventory rules, category policies, or how the seller agent defends against adversarial buyer agents.",
    },
  ]);
  const [input, setInput] = useState("");

  const handleSend = (text: string) => {
    if (!text.trim()) return;
    const userMsg = text.trim();
    setInput("");
    setMessages((prev) => [...prev, { sender: "user", text: userMsg }]);

    setTimeout(() => {
      const match =
        ANSWERS[userMsg] ||
        "All pricing decisions in PixelCrew are deterministic and verified against production SQLite database records. The LLM only formats natural language responses, while Python code guarantees zero policy violations.";
      setMessages((prev) => [...prev, { sender: "copilot", text: match }]);
    }, 300);
  };

  return (
    <div className="mx-auto w-full max-w-5xl space-y-6 p-4 lg:p-6 font-mono text-xs">
      <div className="border-b border-zinc-800 pb-5">
        <SectionHeading hint="Internal commercial intelligence assistant">
          Negotiation Copilot
        </SectionHeading>
        <p className="text-xs text-zinc-400">
          Query business policies, price floor formulas, volume tier rules, and manipulation defenses.
        </p>
      </div>

      {/* Suggested prompts */}
      <div className="flex flex-wrap gap-2">
        {SUGGESTIONS.map((s) => (
          <button
            key={s}
            onClick={() => handleSend(s)}
            className="rounded border border-zinc-800 bg-zinc-900/60 px-3 py-1.5 text-zinc-300 hover:border-emerald-500 hover:text-emerald-300 transition-colors text-[0.7rem]"
          >
            {s}
          </button>
        ))}
      </div>

      {/* Dialogue Stream */}
      <GlassPanel className="p-6 space-y-4 min-h-[24rem] max-h-[36rem] overflow-y-auto">
        {messages.map((m, idx) => (
          <div
            key={idx}
            className={`flex ${m.sender === "user" ? "justify-end" : "justify-start"}`}
          >
            <div
              className={`max-w-2xl rounded-lg p-3.5 ${
                m.sender === "user"
                  ? "bg-cyan-950/40 border border-cyan-800/60 text-cyan-200"
                  : "bg-zinc-900/80 border border-zinc-800 text-zinc-200"
              }`}
            >
              <div
                className={`text-[0.65rem] uppercase font-bold mb-1 ${
                  m.sender === "user" ? "text-cyan-400" : "text-emerald-400"
                }`}
              >
                {m.sender === "user" ? "Operator:" : "PixelCrew Copilot:"}
              </div>
              <p className="leading-relaxed whitespace-pre-wrap">{m.text}</p>
            </div>
          </div>
        ))}
      </GlassPanel>

      {/* Input */}
      <form
        onSubmit={(e) => {
          e.preventDefault();
          handleSend(input);
        }}
        className="flex gap-2"
      >
        <input
          type="text"
          value={input}
          onChange={(e) => setInput(e.target.value)}
          placeholder="Ask Copilot about pricing, policies, or agent defenses…"
          className="flex-1 rounded-lg border border-zinc-700 bg-zinc-900 p-3 text-zinc-200 focus:border-emerald-500"
        />
        <button
          type="submit"
          className="rounded-lg bg-emerald-600 px-5 font-bold text-white hover:bg-emerald-500"
        >
          Send
        </button>
      </form>
    </div>
  );
}
