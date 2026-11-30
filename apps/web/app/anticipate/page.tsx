"use client";

import React, { useState, useEffect } from "react";
import { GlassPanel, SectionHeading } from "@/components/ui/Glass";
import { getApiBase } from "@/lib/api";

interface ProductCandidate {
  id: string;
  name: string;
  category: string;
  colour: string;
  size: string;
  price: number;
  brand: string;
  stock: number;
}

interface StepData {
  word_index: number;
  current_word: string;
  tokens_so_far: string[];
  predicted_filters: {
    category: string | null;
    colour: string | null;
    size: string | null;
    brand: string | null;
    max_price: number | null;
  };
  candidate_count: number;
  top_candidates: ProductCandidate[];
  confidence_score: number;
  decision: "WAIT" | "COMMIT" | "COMMITTED";
  earliness_words_saved: number;
  wasted_searches: number;
  search_executed: boolean;
  correction_active: boolean;
  reason: string;
}

interface SimulationResponse {
  status: string;
  query: string;
  total_words: number;
  committed_at_word: number | null;
  earliness_words_saved: number;
  committed_product: ProductCandidate | null;
  accuracy: boolean;
  wrong_commit: boolean;
  total_searches: number;
  wasted_searches: number;
  corrections_handled: number;
  detected_language: string;
  steps: StepData[];
}

interface CuratedSample {
  id: string;
  type: string;
  label: string;
  query: string;
  description: string;
  target_id: string;
}

interface BenchmarkCategory {
  total: number;
  avg_earliness_words: number;
  accuracy_pct: number;
}

interface BenchmarkResultData {
  scorecard: {
    earliness_words_saved_avg: number;
    accuracy_pct: number;
    baseline_accuracy_pct: number;
    wrong_commits_count: number;
    wrong_commits_pct: number;
    avg_wasted_searches_per_request: number;
    avg_total_searches_per_request: number;
    corrections_successfully_handled: number;
  };
  category_breakdown?: Record<string, BenchmarkCategory>;
}

export default function AnticipatoryCommercePage() {
  const [samples, setSamples] = useState<CuratedSample[]>([]);
  const [selectedSampleId, setSelectedSampleId] = useState<string>("");
  const [customQuery, setCustomQuery] = useState<string>(
    "looking for Adidas black running shoes size 11 under 3500"
  );
  const [confidenceThreshold, setConfidenceThreshold] = useState<number>(0.85);
  const [searchBudgetLimit, setSearchBudgetLimit] = useState<number>(5);

  const [simResult, setSimResult] = useState<SimulationResponse | null>(null);
  const [currentStepIdx, setCurrentStepIdx] = useState<number>(-1);
  const [isPlaying, setIsPlaying] = useState<boolean>(false);
  const [playbackSpeed, setPlaybackSpeed] = useState<number>(650); // ms per word
  const [isLoading, setIsLoading] = useState<boolean>(false);

  // Voice speech-to-text state
  const [isListening, setIsListening] = useState<boolean>(false);
  const [voiceError, setVoiceError] = useState<string | null>(null);

  // Benchmark state
  const [isBenchmarking, setIsBenchmarking] = useState<boolean>(false);
  const [benchmarkResult, setBenchmarkResult] = useState<BenchmarkResultData | null>(null);

  // Load curated samples
  useEffect(() => {
    fetch(`${getApiBase()}/api/anticipatory/samples`)
      .then((res) => res.json())
      .then((data: CuratedSample[]) => {
        setSamples(data);
        if (data.length > 0) {
          setSelectedSampleId(data[0].id);
          setCustomQuery(data[0].query);
        }
      })
      .catch((err) => console.error("Failed to load samples:", err));
  }, []);

  // Fetch simulation
  const handleRunSimulation = async (queryText?: string) => {
    const q = queryText || customQuery;
    if (!q.trim()) return;

    setIsLoading(true);
    setIsPlaying(false);
    setCurrentStepIdx(-1);

    try {
      const res = await fetch(`${getApiBase()}/api/anticipatory/simulate`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          query: q,
          confidence_threshold: confidenceThreshold,
          search_budget_limit: searchBudgetLimit,
        }),
      });
      const data: SimulationResponse = await res.json();
      setSimResult(data);
      // Automatically begin playback
      setCurrentStepIdx(0);
      setIsPlaying(true);
    } catch (err) {
      alert("Error contacting Anticipatory API: " + String(err));
    } finally {
      setIsLoading(false);
    }
  };

  // Playback timer
  useEffect(() => {
    let timer: ReturnType<typeof setTimeout> | null = null;
    if (isPlaying && simResult && currentStepIdx < simResult.steps.length - 1) {
      timer = setTimeout(() => {
        setCurrentStepIdx((prev) => prev + 1);
      }, playbackSpeed);
    } else if (currentStepIdx >= (simResult?.steps.length ?? 0) - 1) {
      setIsPlaying(false);
    }
    return () => {
      if (timer) clearTimeout(timer);
    };
  }, [isPlaying, currentStepIdx, simResult, playbackSpeed]);

  // Voice input via Web Speech API (Stretch Goal)
  const toggleVoiceInput = () => {
    if (isListening) {
      setIsListening(false);
      return;
    }

    const win = typeof window !== "undefined" ? (window as unknown as Record<string, unknown>) : {};
    const SpeechRecognitionClass = (win.SpeechRecognition || win.webkitSpeechRecognition) as
      | (new () => {
          continuous: boolean;
          interimResults: boolean;
          lang: string;
          start: () => void;
          onstart: () => void;
          onresult: (e: { results: Iterable<{ 0: { transcript: string } }> }) => void;
          onerror: (e: { error: string }) => void;
          onend: () => void;
        })
      | undefined;

    if (!SpeechRecognitionClass) {
      setVoiceError("Speech recognition not supported in this browser. Please use Google Chrome.");
      return;
    }

    try {
      const recognition = new SpeechRecognitionClass();
      recognition.continuous = false;
      recognition.interimResults = true;
      recognition.lang = "en-IN"; // Supports Indian English and Hindi accent

      recognition.onstart = () => {
        setIsListening(true);
        setVoiceError(null);
      };

      recognition.onresult = (event) => {
        const transcript = Array.from(event.results)
          .map((result) => result[0].transcript)
          .join("");
        setCustomQuery(transcript);
      };

      recognition.onerror = (event) => {
        setVoiceError(`Voice input error: ${event.error}`);
        setIsListening(false);
      };

      recognition.onend = () => {
        setIsListening(false);
        // Automatically run simulation on transcribed speech
        if (customQuery.trim()) {
          handleRunSimulation(customQuery);
        }
      };

      recognition.start();
    } catch (e) {
      setVoiceError(String(e));
      setIsListening(false);
    }
  };

  // Run full official benchmark
  const handleRunBenchmark = async () => {
    setIsBenchmarking(true);
    try {
      const res = await fetch(`${getApiBase()}/api/anticipatory/benchmark`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ max_samples: 300 }),
      });
      const data = await res.json();
      setBenchmarkResult(data);
    } catch (err) {
      alert("Benchmark failed: " + String(err));
    } finally {
      setIsBenchmarking(false);
    }
  };

  const currentStep: StepData | null =
    simResult && currentStepIdx >= 0 && currentStepIdx < simResult.steps.length
      ? simResult.steps[currentStepIdx]
      : null;

  return (
    <div className="mx-auto w-full max-w-7xl space-y-6 p-4 lg:p-6 font-sans">
      {/* Top Banner */}
      <div className="flex flex-col justify-between gap-4 border-b border-zinc-800 pb-5 sm:flex-row sm:items-center">
        <div>
          <div className="flex items-center gap-2 mb-1">
            <span className="rounded bg-emerald-950/80 px-2.5 py-0.5 text-[0.65rem] font-bold text-emerald-400 border border-emerald-700/60 uppercase tracking-widest">
              PixelCrew Autonomous Engine
            </span>
            <span className="rounded bg-sky-950/60 px-2 py-0.5 text-[0.65rem] font-semibold text-sky-300 border border-sky-800/50">
              Anticipatory Commerce
            </span>
          </div>
          <SectionHeading hint="Real-time filter prediction, mid-sentence corrections & early product commits">
            Anticipatory Commerce
          </SectionHeading>
        </div>

        <button
          onClick={handleRunBenchmark}
          disabled={isBenchmarking}
          className="rounded-lg border border-emerald-500/50 bg-emerald-950/40 px-4 py-2 text-xs font-bold text-emerald-300 hover:bg-emerald-900/60 disabled:opacity-50 transition-all shadow-[0_0_15px_rgba(16,185,129,0.2)]"
        >
          {isBenchmarking ? "Running 300 Requests Benchmark…" : "Run Evaluation Benchmark (dev.jsonl)"}
        </button>
      </div>

      {/* Benchmark Scorecard Modal / Panel */}
      {benchmarkResult && (
        <GlassPanel className="p-5 border-emerald-500/50 bg-emerald-950/20 space-y-4">
          <div className="flex justify-between items-center border-b border-zinc-800 pb-3">
            <div>
              <h3 className="text-sm font-bold text-emerald-300">
                Evaluation Benchmark Results (300 Requests)
              </h3>
              <p className="text-[0.7rem] text-zinc-400">
                Performance metrics on query streams
              </p>
            </div>
            <button
              onClick={() => setBenchmarkResult(null)}
              className="text-xs text-zinc-400 hover:text-zinc-200"
            >
              Close
            </button>
          </div>

          <div className="grid grid-cols-2 sm:grid-cols-4 gap-4">
            <div className="rounded border border-zinc-800 bg-zinc-900/60 p-3">
              <span className="text-[0.65rem] uppercase text-zinc-400 block">Avg Earliness</span>
              <span className="text-lg font-bold text-emerald-400">
                {benchmarkResult.scorecard.earliness_words_saved_avg} words early
              </span>
              <span className="text-[0.6rem] text-zinc-500 block">Ahead of user completion</span>
            </div>
            <div className="rounded border border-zinc-800 bg-zinc-900/60 p-3">
              <span className="text-[0.65rem] uppercase text-zinc-400 block">Accuracy</span>
              <span className="text-lg font-bold text-emerald-400">
                {benchmarkResult.scorecard.accuracy_pct}%
              </span>
              <span className="text-[0.6rem] text-zinc-500 block">
                Baseline: {benchmarkResult.scorecard.baseline_accuracy_pct}%
              </span>
            </div>
            <div className="rounded border border-zinc-800 bg-zinc-900/60 p-3">
              <span className="text-[0.65rem] uppercase text-zinc-400 block">Wrong Commits</span>
              <span className="text-lg font-bold text-emerald-300">
                {benchmarkResult.scorecard.wrong_commits_count} ({benchmarkResult.scorecard.wrong_commits_pct}%)
              </span>
              <span className="text-[0.6rem] text-zinc-500 block">Target: near zero</span>
            </div>
            <div className="rounded border border-zinc-800 bg-zinc-900/60 p-3">
              <span className="text-[0.65rem] uppercase text-zinc-400 block">Wasted Searches</span>
              <span className="text-lg font-bold text-cyan-400">
                {benchmarkResult.scorecard.avg_wasted_searches_per_request} / req
              </span>
              <span className="text-[0.6rem] text-zinc-500 block">
                Total searches: {benchmarkResult.scorecard.avg_total_searches_per_request}
              </span>
            </div>
          </div>

          {/* Breakdown Table */}
          {benchmarkResult.category_breakdown && (
            <div className="overflow-x-auto">
              <table className="w-full text-left text-xs font-mono">
                <thead>
                  <tr className="border-b border-zinc-800 text-[0.65rem] text-zinc-400">
                    <th className="py-1">Category / Type</th>
                    <th className="py-1">Total Requests</th>
                    <th className="py-1">Avg Earliness (Words Saved)</th>
                    <th className="py-1">Accuracy %</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-zinc-800/60 text-zinc-300">
                  {Object.entries(benchmarkResult.category_breakdown).map(([k, v]) => (
                    <tr key={k}>
                      <td className="py-1.5 font-bold uppercase">{k.replace("_", " ")}</td>
                      <td className="py-1.5">{v.total}</td>
                      <td className="py-1.5 text-emerald-400 font-bold">{v.avg_earliness_words} words</td>
                      <td className="py-1.5 text-cyan-300 font-bold">{v.accuracy_pct}%</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          )}
        </GlassPanel>
      )}

      {/* Main Interactive Grid */}
      <div className="grid grid-cols-1 lg:grid-cols-[22rem_1fr] gap-6">
        {/* Left Control & Configuration Panel */}
        <GlassPanel className="p-5 space-y-4 font-mono text-xs">
          <div>
            <label className="block text-zinc-400 font-semibold mb-1 uppercase tracking-wider text-[0.65rem]">
              Curated Scenario Presets:
            </label>
            <select
              value={selectedSampleId}
              onChange={(e) => {
                setSelectedSampleId(e.target.value);
                const s = samples.find((x) => x.id === e.target.value);
                if (s) {
                  setCustomQuery(s.query);
                  handleRunSimulation(s.query);
                }
              }}
              className="w-full rounded border border-zinc-700 bg-zinc-900 p-2 text-xs text-zinc-200 focus:border-emerald-500"
            >
              {samples.map((s) => (
                <option key={s.id} value={s.id}>
                  {s.label}
                </option>
              ))}
            </select>
          </div>

          <div>
            <div className="flex justify-between items-center mb-1">
              <label className="block text-zinc-400 font-semibold uppercase tracking-wider text-[0.65rem]">
                Shopper Request Stream:
              </label>
              <button
                onClick={toggleVoiceInput}
                className={`flex items-center gap-1 px-2 py-0.5 rounded text-[0.65rem] border transition-colors ${
                  isListening
                    ? "border-rose-500 bg-rose-950/60 text-rose-300 animate-pulse"
                    : "border-zinc-700 bg-zinc-800 text-zinc-300 hover:text-zinc-100"
                }`}
                title="Speak request using microphone (Web Speech API)"
              >
                {isListening ? "Listening…" : "Voice Input"}
              </button>
            </div>
            <textarea
              rows={3}
              value={customQuery}
              onChange={(e) => setCustomQuery(e.target.value)}
              placeholder="Type request or speak (e.g. black running shoes size 9 under 2000...)"
              className="w-full rounded border border-zinc-700 bg-zinc-900 p-2 text-xs text-zinc-200 font-sans"
            />
            {voiceError && <p className="text-[0.65rem] text-rose-400 mt-1">{voiceError}</p>}
          </div>

          {/* Tunable Hyperparameters */}
          <div className="space-y-3 rounded border border-zinc-800 bg-zinc-900/40 p-3">
            <span className="text-[0.65rem] font-bold uppercase text-zinc-300 block">
              Agent Sensitivity Parameters:
            </span>

            <div>
              <div className="flex justify-between text-[0.65rem] text-zinc-400 mb-1">
                <span>Commit Confidence Threshold:</span>
                <span className="font-bold text-emerald-400">{Math.round(confidenceThreshold * 100)}%</span>
              </div>
              <input
                type="range"
                min={0.65}
                max={0.95}
                step={0.05}
                value={confidenceThreshold}
                onChange={(e) => setConfidenceThreshold(parseFloat(e.target.value))}
                className="w-full accent-emerald-500 cursor-pointer"
              />
            </div>

            <div>
              <div className="flex justify-between text-[0.65rem] text-zinc-400 mb-1">
                <span>Search Budget Limit:</span>
                <span className="font-bold text-cyan-400">{searchBudgetLimit} searches</span>
              </div>
              <input
                type="range"
                min={2}
                max={10}
                step={1}
                value={searchBudgetLimit}
                onChange={(e) => setSearchBudgetLimit(parseInt(e.target.value))}
                className="w-full accent-cyan-500 cursor-pointer"
              />
            </div>

            <div>
              <div className="flex justify-between text-[0.65rem] text-zinc-400 mb-1">
                <span>Streaming Speed:</span>
                <span className="font-bold text-zinc-300">{playbackSpeed}ms / word</span>
              </div>
              <input
                type="range"
                min={250}
                max={1200}
                step={50}
                value={playbackSpeed}
                onChange={(e) => setPlaybackSpeed(parseInt(e.target.value))}
                className="w-full accent-zinc-500 cursor-pointer"
              />
            </div>
          </div>

          <div className="pt-1 space-y-2">
            <button
              onClick={() => handleRunSimulation()}
              disabled={isLoading || !customQuery.trim()}
              className="w-full rounded-lg bg-emerald-600 p-2.5 font-bold text-white hover:bg-emerald-500 disabled:opacity-50 transition-all shadow-[0_0_15px_rgba(16,185,129,0.3)]"
            >
              {isLoading ? "Analyzing Request…" : "Stream & Anticipate Intent"}
            </button>

            {simResult && (
              <div className="flex gap-2">
                <button
                  onClick={() => setIsPlaying(!isPlaying)}
                  className="flex-1 rounded border border-zinc-700 bg-zinc-800 p-1.5 text-xs text-zinc-200 hover:bg-zinc-700"
                >
                  {isPlaying ? "Pause" : "Resume"}
                </button>
                <button
                  onClick={() => {
                    if (currentStepIdx < simResult.steps.length - 1) {
                      setCurrentStepIdx((prev) => prev + 1);
                    }
                  }}
                  disabled={currentStepIdx >= simResult.steps.length - 1}
                  className="flex-1 rounded border border-zinc-700 bg-zinc-800 p-1.5 text-xs text-zinc-200 hover:bg-zinc-700 disabled:opacity-40"
                >
                  Step Next
                </button>
                <button
                  onClick={() => {
                    setCurrentStepIdx(0);
                    setIsPlaying(false);
                  }}
                  className="rounded border border-zinc-700 bg-zinc-800 px-3 p-1.5 text-xs text-zinc-400 hover:text-zinc-200"
                >
                  Reset
                </button>
              </div>
            )}
          </div>
        </GlassPanel>

        {/* Right Word Stream & Agent Telemetry Dashboard */}
        <div className="space-y-6">
          {/* Word Stream Visualizer */}
          <GlassPanel className="p-5 space-y-4">
            <div className="flex items-center justify-between border-b border-zinc-800 pb-3">
              <span className="text-xs font-mono uppercase tracking-wider text-zinc-400">
                Word-by-Word Stream Arrival
              </span>
              {simResult && (
                <div className="flex items-center gap-2">
                  <span className="text-xs font-mono text-zinc-400">
                    Word {(currentStepIdx >= 0 ? currentStepIdx + 1 : 0)} of {simResult.total_words}
                  </span>
                  {simResult.detected_language === "hinglish" && (
                    <span className="rounded bg-amber-950/60 px-2 py-0.5 text-[0.65rem] font-bold text-amber-300 border border-amber-800/60">
                      Hinglish Code-Mixed
                    </span>
                  )}
                </div>
              )}
            </div>

            {/* Word Chips */}
            {simResult ? (
              <div className="flex flex-wrap gap-2 min-h-[4rem] items-center p-3 rounded-lg bg-zinc-950/60 border border-zinc-800/80">
                {simResult.steps.map((st, idx) => {
                  const isProcessed = idx <= currentStepIdx;
                  const isCurrent = idx === currentStepIdx;
                  const wasCommittedHere =
                    simResult.committed_at_word === st.word_index;

                  return (
                    <span
                      key={idx}
                      className={`px-2.5 py-1 rounded text-xs font-mono transition-all duration-200 ${
                        isCurrent
                          ? "bg-emerald-600 text-white font-bold ring-2 ring-emerald-400 scale-105 shadow-[0_0_12px_rgba(16,185,129,0.5)]"
                          : isProcessed
                          ? wasCommittedHere
                            ? "bg-emerald-950 text-emerald-300 border border-emerald-500 font-bold"
                            : "bg-zinc-800 text-zinc-200 border border-zinc-700"
                          : "bg-zinc-900/40 text-zinc-600 border border-zinc-800/40"
                      }`}
                    >
                      {st.current_word}
                      {wasCommittedHere && (
                        <span className="ml-1.5 text-[0.65rem] text-emerald-400">COMMIT</span>
                      )}
                    </span>
                  );
                })}
              </div>
            ) : (
              <div className="p-8 text-center text-xs font-mono text-zinc-500">
                Select a preset on the left or type your request, then click &ldquo;Stream & Anticipate Intent&rdquo;.
              </div>
            )}

            {/* Mid-stream Correction Alert */}
            {currentStep?.correction_active && (
              <div className="rounded border border-amber-600/50 bg-amber-950/40 p-2.5 text-xs font-mono text-amber-300 flex items-center justify-between">
                <span>Correction Handled: Previous search invalidated & filter updated.</span>
                <span className="rounded bg-amber-900/60 px-2 py-0.5 text-[0.65rem] font-bold">
                  Zero Error Retention
                </span>
              </div>
            )}

            {/* Agent Decision & Confidence Gauge */}
            {currentStep && (
              <div className="grid grid-cols-1 sm:grid-cols-3 gap-4 pt-2">
                {/* Decision Box */}
                <div
                  className={`rounded-lg p-3.5 border font-mono ${
                    currentStep.decision === "COMMIT" || currentStep.decision === "COMMITTED"
                      ? "border-emerald-500 bg-emerald-950/40 text-emerald-300"
                      : "border-amber-600/50 bg-amber-950/30 text-amber-300"
                  }`}
                >
                  <span className="text-[0.65rem] uppercase block text-zinc-400 mb-0.5">
                    Agent Decision:
                  </span>
                  <div className="text-base font-bold flex items-center gap-2">
                    {currentStep.decision === "COMMIT" && "COMMIT NOW"}
                    {currentStep.decision === "COMMITTED" && "COMMITTED"}
                    {currentStep.decision === "WAIT" && "WAIT FOR WORDS"}
                  </div>
                  <p className="text-[0.7rem] text-zinc-400 mt-1">{currentStep.reason}</p>
                </div>

                {/* Confidence Meter */}
                <div className="rounded-lg border border-zinc-800 bg-zinc-900/50 p-3.5 font-mono">
                  <div className="flex justify-between items-center mb-1">
                    <span className="text-[0.65rem] uppercase text-zinc-400">Confidence Score:</span>
                    <span className="text-sm font-bold text-emerald-400">
                      {Math.round(currentStep.confidence_score * 100)}%
                    </span>
                  </div>
                  <div className="w-full bg-zinc-800 h-2 rounded-full overflow-hidden mb-1">
                    <div
                      className="bg-emerald-500 h-full transition-all duration-300"
                      style={{ width: `${Math.round(currentStep.confidence_score * 100)}%` }}
                    />
                  </div>
                  <span className="text-[0.65rem] text-zinc-500">
                    Threshold: {Math.round(confidenceThreshold * 100)}%
                  </span>
                </div>

                {/* Metric Summary */}
                <div className="rounded-lg border border-zinc-800 bg-zinc-900/50 p-3.5 font-mono space-y-1">
                  <div className="flex justify-between text-xs">
                    <span className="text-zinc-400">Matching Candidates:</span>
                    <span className="font-bold text-zinc-200">{currentStep.candidate_count}</span>
                  </div>
                  <div className="flex justify-between text-xs">
                    <span className="text-zinc-400">Earliness Saved:</span>
                    <span className="font-bold text-emerald-400">
                      {simResult?.earliness_words_saved || 0} words
                    </span>
                  </div>
                  <div className="flex justify-between text-xs">
                    <span className="text-zinc-400">Wasted Searches:</span>
                    <span className="font-bold text-cyan-400">{currentStep.wasted_searches}</span>
                  </div>
                </div>
              </div>
            )}
          </GlassPanel>

          {/* Predicted Filters HUD & Candidate Products */}
          {currentStep && (
            <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
              {/* Predicted Filters */}
              <GlassPanel className="p-5 space-y-3 font-mono">
                <h3 className="text-xs uppercase font-bold text-zinc-400 border-b border-zinc-800 pb-2">
                  Predicted Filter State (Step {currentStep.word_index})
                </h3>

                <div className="space-y-2 text-xs">
                  <div className="flex justify-between py-1 border-b border-zinc-800/40">
                    <span className="text-zinc-500">Category:</span>
                    <span className="font-bold text-zinc-200">
                      {currentStep.predicted_filters.category || "—"}
                    </span>
                  </div>
                  <div className="flex justify-between py-1 border-b border-zinc-800/40">
                    <span className="text-zinc-500">Colour:</span>
                    <span className="font-bold text-zinc-200 capitalize">
                      {currentStep.predicted_filters.colour || "—"}
                    </span>
                  </div>
                  <div className="flex justify-between py-1 border-b border-zinc-800/40">
                    <span className="text-zinc-500">Size:</span>
                    <span className="font-bold text-zinc-200">
                      {currentStep.predicted_filters.size || "—"}
                    </span>
                  </div>
                  <div className="flex justify-between py-1 border-b border-zinc-800/40">
                    <span className="text-zinc-500">Brand:</span>
                    <span className="font-bold text-zinc-200">
                      {currentStep.predicted_filters.brand || "—"}
                    </span>
                  </div>
                  <div className="flex justify-between py-1">
                    <span className="text-zinc-500">Max Budget:</span>
                    <span className="font-bold text-emerald-400">
                      {currentStep.predicted_filters.max_price
                        ? `₹${currentStep.predicted_filters.max_price.toLocaleString("en-IN")}`
                        : "—"}
                    </span>
                  </div>
                </div>
              </GlassPanel>

              {/* Candidate Products or Committed Product */}
              <GlassPanel className="p-5 space-y-3 font-mono">
                <div className="flex justify-between items-center border-b border-zinc-800 pb-2">
                  <h3 className="text-xs uppercase font-bold text-zinc-400">
                    {simResult?.committed_product && (currentStep.decision === "COMMIT" || currentStep.decision === "COMMITTED")
                      ? "Committed Product (Final Selection)"
                      : "Early Search Candidates"}
                  </h3>
                  <span className="text-[0.65rem] text-zinc-500">
                    {currentStep.top_candidates.length} candidate(s)
                  </span>
                </div>

                {simResult?.committed_product && (currentStep.decision === "COMMIT" || currentStep.decision === "COMMITTED") ? (
                  <div className="rounded-lg border border-emerald-500/60 bg-emerald-950/30 p-4 space-y-2">
                    <div className="flex justify-between items-start">
                      <div>
                        <span className="rounded bg-emerald-900/80 px-2 py-0.5 text-[0.6rem] font-bold text-emerald-300">
                          TARGET PRODUCT COMMITTED
                        </span>
                        <h4 className="text-sm font-bold text-zinc-100 mt-1">
                          {simResult.committed_product.name}
                        </h4>
                      </div>
                      <span className="text-sm font-bold text-emerald-400">
                        ₹{simResult.committed_product.price.toLocaleString("en-IN")}
                      </span>
                    </div>

                    <div className="grid grid-cols-3 gap-2 text-[0.7rem] text-zinc-400 pt-2 border-t border-emerald-900/40">
                      <div>
                        <span className="block text-zinc-500 text-[0.6rem]">ID:</span>
                        <span className="font-mono text-zinc-300">{simResult.committed_product.id}</span>
                      </div>
                      <div>
                        <span className="block text-zinc-500 text-[0.6rem]">Brand:</span>
                        <span className="text-zinc-300">{simResult.committed_product.brand}</span>
                      </div>
                      <div>
                        <span className="block text-zinc-500 text-[0.6rem]">In Stock:</span>
                        <span className="text-emerald-400 font-bold">{simResult.committed_product.stock} units</span>
                      </div>
                    </div>

                    <div className="rounded bg-emerald-900/40 p-2 text-[0.65rem] text-emerald-200 mt-2">
                      <strong>Earliness:</strong> Committed at word {simResult.committed_at_word} of {simResult.total_words} ({simResult.earliness_words_saved} words before user finished request).
                    </div>
                  </div>
                ) : currentStep.top_candidates.length > 0 ? (
                  <div className="space-y-2 max-h-48 overflow-y-auto pr-1">
                    {currentStep.top_candidates.map((cand) => (
                      <div
                        key={cand.id}
                        className="rounded border border-zinc-800 bg-zinc-900/60 p-2.5 flex justify-between items-center text-xs"
                      >
                        <div>
                          <div className="font-bold text-zinc-200">{cand.name}</div>
                          <div className="text-[0.65rem] text-zinc-400">
                            {cand.brand} • {cand.colour} • Size {cand.size}
                          </div>
                        </div>
                        <div className="text-right">
                          <div className="font-bold text-emerald-400">
                            ₹{cand.price.toLocaleString("en-IN")}
                          </div>
                          <div className="text-[0.6rem] text-zinc-500">{cand.stock} in stock</div>
                        </div>
                      </div>
                    ))}
                  </div>
                ) : (
                  <div className="p-6 text-center text-xs text-zinc-500">
                    No matching candidates found in catalogue.
                  </div>
                )}
              </GlassPanel>
            </div>
          )}
        </div>
      </div>
    </div>
  );
}
