// made by murari ambati
"use client";

import React, { useState, useEffect, useMemo, useCallback } from "react";
import { Pause, Play } from "lucide-react";
import { AIInsightsPanel } from "@/components/ai-insights-panel";

// ---------------------------------------------------------------------------
// Types
// ---------------------------------------------------------------------------

interface PolicyMetric {
  sensitivity: number;
  specificity: number;
  cancers_detected: number;
  false_positives: number;
  cost_cumulative: number;
  qalys_gained: number;
}

interface SimulationFrame {
  frame: number;
  year: number;
  progress: number;
  policies: Record<string, PolicyMetric>;
}

interface TimeSeriesPoint {
  year: number;
  [key: string]: number;
}

// ---------------------------------------------------------------------------
// Mock Simulation Data Generator
// ---------------------------------------------------------------------------

function generateSimulationFrames(
  policyIds: string[],
  horizonYears: number
): SimulationFrame[] {
  const frames: SimulationFrame[] = [];
  const nFrames = horizonYears * 4;

  for (let f = 0; f < nFrames; f++) {
    const year = f / 4;
    const policies: Record<string, PolicyMetric> = {};

    policyIds.forEach((pid, i) => {
      policies[pid] = {
        sensitivity: 0.78 + i * 0.04 + (year / horizonYears) * 0.05,
        specificity: 0.93 - i * 0.01 - (year / horizonYears) * 0.02,
        cancers_detected: Math.round(5 + year * 2.5 + i * 3),
        false_positives: Math.round(20 + year * 1.5 - i * 3),
        cost_cumulative: Math.round(80000 + year * 25000 + i * 15000),
        qalys_gained: Math.round((year * 1.8 + i * 0.5) * 100) / 100,
      };
    });

    frames.push({ frame: f, year: Math.round(year * 100) / 100, progress: (f + 1) / nFrames, policies });
  }

  return frames;
}

// ---------------------------------------------------------------------------
// Colour Palette
// ---------------------------------------------------------------------------

const POLICY_COLOURS = [
  { bg: "bg-indigo-500", text: "text-indigo-400", border: "border-indigo-500", hex: "#818cf8" },
  { bg: "bg-emerald-500", text: "text-emerald-400", border: "border-emerald-500", hex: "#34d399" },
  { bg: "bg-amber-500", text: "text-amber-400", border: "border-amber-500", hex: "#fbbf24" },
  { bg: "bg-rose-500", text: "text-rose-400", border: "border-rose-500", hex: "#fb7185" },
];

// ---------------------------------------------------------------------------
// Sparkline Component
// ---------------------------------------------------------------------------

function Sparkline({
  data,
  colour,
  width = 120,
  height = 32,
}: {
  data: number[];
  colour: string;
  width?: number;
  height?: number;
}) {
  if (data.length < 2) return null;

  const min = Math.min(...data);
  const max = Math.max(...data);
  const range = max - min || 1;

  const points = data
    .map((v, i) => {
      const x = (i / (data.length - 1)) * width;
      const y = height - ((v - min) / range) * height;
      return `${x},${y}`;
    })
    .join(" ");

  return (
    <svg width={width} height={height} className="inline-block">
      <polyline
        points={points}
        fill="none"
        stroke={colour}
        strokeWidth="1.5"
        strokeLinecap="round"
        strokeLinejoin="round"
      />
    </svg>
  );
}

// ---------------------------------------------------------------------------
// Metric Card
// ---------------------------------------------------------------------------

function MetricCard({
  label,
  value,
  unit,
  sparkData,
  colour,
  trend,
}: {
  label: string;
  value: string;
  unit?: string;
  sparkData: number[];
  colour: string;
  trend?: "up" | "down" | "flat";
}) {
  const trendIcon = trend === "up" ? "↑" : trend === "down" ? "↓" : "→";
  const trendColor =
    trend === "up" ? "text-emerald-400" : trend === "down" ? "text-rose-400" : "text-muted-foreground";

  return (
    <div className="rounded-xl bg-card border p-3">
      <div className="flex items-center justify-between mb-1">
        <p className="text-xs text-muted-foreground">{label}</p>
        <span className={`text-xs ${trendColor}`}>{trendIcon}</span>
      </div>
      <p className="text-xl font-bold text-foreground">
        {value}
        {unit && <span className="text-sm text-muted-foreground ml-1">{unit}</span>}
      </p>
      <div className="mt-2">
        <Sparkline data={sparkData} colour={colour} />
      </div>
    </div>
  );
}

// ---------------------------------------------------------------------------
// Bar Chart
// ---------------------------------------------------------------------------

function ComparisonBar({
  policyId,
  value,
  maxValue,
  colourIdx,
  label,
}: {
  policyId: string;
  value: number;
  maxValue: number;
  colourIdx: number;
  label: string;
}) {
  const pct = Math.min(100, (value / maxValue) * 100);
  const c = POLICY_COLOURS[colourIdx % POLICY_COLOURS.length];

  return (
    <div className="flex items-center gap-2">
      <span className="text-xs text-muted-foreground w-24 truncate">{policyId}</span>
      <div className="flex-1 h-5 bg-muted rounded overflow-hidden">
        <div
          className={`h-full ${c.bg} rounded transition-all duration-500`}
          style={{ width: `${pct}%` }}
        />
      </div>
      <span className="text-xs text-foreground w-16 text-right">{label}</span>
    </div>
  );
}

// ---------------------------------------------------------------------------
// Main Page
// ---------------------------------------------------------------------------

const POLICIES = [
  { id: "risk-stratified", name: "Risk-Stratified" },
  { id: "annual-all", name: "Annual Universal" },
  { id: "biennial-50+", name: "Biennial 50+" },
  { id: "ai-adaptive", name: "AI-Adaptive" },
];

export default function PolicyDashboardPage() {
  const [isPlaying, setIsPlaying] = useState(false);
  const [currentFrame, setCurrentFrame] = useState(0);
  const [selectedPolicies, setSelectedPolicies] = useState<string[]>([
    "risk-stratified",
    "ai-adaptive",
    "biennial-50+",
  ]);
  const [horizonYears] = useState(10);
  const [speed, setSpeed] = useState(1);
  const [mounted, setMounted] = useState(false);

  useEffect(() => { setMounted(true); }, []);

  // Deterministic frame generation
  const frames = useMemo(
    () => generateSimulationFrames(selectedPolicies, horizonYears),
    [selectedPolicies, horizonYears]
  );

  // Reset frame when policies change
  useEffect(() => { setCurrentFrame(0); }, [selectedPolicies, horizonYears]);

  // Animation loop
  useEffect(() => {
    if (!isPlaying) return;
    const interval = setInterval(() => {
      setCurrentFrame((prev) => {
        if (prev >= frames.length - 1) {
          setIsPlaying(false);
          return prev;
        }
        return prev + speed;
      });
    }, 200);
    return () => clearInterval(interval);
  }, [isPlaying, speed, frames]);

  const currentData = frames[Math.min(currentFrame, frames.length - 1)];

  // Build time series for sparklines
  const getTimeSeries = useCallback(
    (policyId: string, metric: keyof PolicyMetric): number[] => {
      return frames
        .slice(0, currentFrame + 1)
        .map((f) => f.policies[policyId]?.[metric] ?? 0);
    },
    [currentFrame]
  );

  const togglePolicy = (pid: string) => {
    setSelectedPolicies((prev) =>
      prev.includes(pid) ? prev.filter((p) => p !== pid) : [...prev, pid]
    );
  };

  if (!mounted || !currentData) {
    return (
      <div className="container mx-auto px-4 py-8">
        <div className="animate-pulse space-y-4">
          <div className="h-8 w-64 rounded bg-muted" />
          <div className="h-4 w-96 rounded bg-muted" />
          <div className="h-64 rounded-xl bg-muted" />
        </div>
      </div>
    );
  }

  return (
    <div>
      <div className="container mx-auto px-4 py-8">
        {/* Header */}
        <header className="mb-6">
          <h1 className="text-3xl font-bold tracking-tight">
            Real-Time Policy Simulator
          </h1>
          <p className="mt-1 text-muted-foreground">
            Live streaming comparison of screening policies across simulated
            population cohorts — watch metrics evolve over time.
          </p>
        </header>

        {/* Controls */}
        <div className="flex flex-wrap items-center gap-3 mb-6 rounded-xl bg-card border p-4">
          <button
            onClick={() => setIsPlaying(!isPlaying)}
            className="rounded-lg bg-primary px-5 py-2 font-medium text-primary-foreground hover:bg-primary/90 transition-colors"
          >
            {isPlaying ? <><Pause className="h-4 w-4 inline" /> Pause</> : <><Play className="h-4 w-4 inline" /> Play</>}
          </button>

          <button
            onClick={() => {
              setCurrentFrame(0);
              setIsPlaying(false);
            }}
            className="rounded-lg bg-secondary px-4 py-2 text-sm text-secondary-foreground hover:bg-secondary/80"
          >
            Reset
          </button>

          <div className="flex items-center gap-2 ml-4">
            <span className="text-xs text-muted-foreground">Speed:</span>
            {[1, 2, 4].map((s) => (
              <button
                key={s}
                onClick={() => setSpeed(s)}
                className={`rounded px-2 py-1 text-xs ${
                  speed === s
                    ? "bg-primary text-primary-foreground"
                    : "bg-secondary text-muted-foreground hover:bg-secondary/80"
                }`}
              >
                {s}x
              </button>
            ))}
          </div>

          <div className="ml-auto flex gap-2">
            {POLICIES.map((p, i) => (
              <button
                key={p.id}
                onClick={() => togglePolicy(p.id)}
                className={`rounded-full px-3 py-1 text-xs border ${
                  selectedPolicies.includes(p.id)
                    ? `${POLICY_COLOURS[i % POLICY_COLOURS.length].border} ${POLICY_COLOURS[i % POLICY_COLOURS.length].text} bg-muted`
                    : "border text-muted-foreground bg-card"
                }`}
              >
                {p.name}
              </button>
            ))}
          </div>
        </div>

        {/* Progress Bar */}
        <div className="mb-6">
          <div className="flex items-center justify-between text-xs text-muted-foreground mb-1">
            <span>Year 0</span>
            <span className="text-foreground font-medium">
              Year {currentData.year.toFixed(1)} / {horizonYears}
            </span>
            <span>Year {horizonYears}</span>
          </div>
          <div className="h-2 bg-muted rounded-full overflow-hidden">
            <div
              className="h-full bg-primary transition-all duration-200"
              style={{ width: `${currentData.progress * 100}%` }}
            />
          </div>
        </div>

        {/* Per-Policy Metric Cards */}
        {selectedPolicies.map((pid, pIdx) => {
          const metrics = currentData.policies[pid];
          if (!metrics) return null;
          const c = POLICY_COLOURS[pIdx % POLICY_COLOURS.length];

          return (
            <div key={pid} className="mb-6">
              <h3 className={`text-sm font-semibold ${c.text} mb-2`}>
                {POLICIES.find((p) => p.id === pid)?.name || pid}
              </h3>
              <div className="grid grid-cols-2 sm:grid-cols-3 lg:grid-cols-6 gap-3">
                <MetricCard
                  label="Sensitivity"
                  value={`${(metrics.sensitivity * 100).toFixed(1)}`}
                  unit="%"
                  sparkData={getTimeSeries(pid, "sensitivity")}
                  colour={c.hex}
                  trend="up"
                />
                <MetricCard
                  label="Specificity"
                  value={`${(metrics.specificity * 100).toFixed(1)}`}
                  unit="%"
                  sparkData={getTimeSeries(pid, "specificity")}
                  colour={c.hex}
                  trend="down"
                />
                <MetricCard
                  label="Cancers Found"
                  value={`${metrics.cancers_detected}`}
                  sparkData={getTimeSeries(pid, "cancers_detected")}
                  colour={c.hex}
                  trend="up"
                />
                <MetricCard
                  label="False Positives"
                  value={`${metrics.false_positives}`}
                  sparkData={getTimeSeries(pid, "false_positives")}
                  colour={c.hex}
                  trend="up"
                />
                <MetricCard
                  label="Cumulative Cost"
                  value={`$${(metrics.cost_cumulative / 1000).toFixed(0)}k`}
                  sparkData={getTimeSeries(pid, "cost_cumulative")}
                  colour={c.hex}
                  trend="up"
                />
                <MetricCard
                  label="QALYs Gained"
                  value={`${metrics.qalys_gained.toFixed(1)}`}
                  sparkData={getTimeSeries(pid, "qalys_gained")}
                  colour={c.hex}
                  trend="up"
                />
              </div>
            </div>
          );
        })}

        {/* Comparative Bar Charts */}
        <div className="grid gap-6 lg:grid-cols-2 mt-6">
          <div className="rounded-xl bg-card border p-4">
            <h3 className="text-sm font-semibold text-foreground mb-3">
              Detection Rate Comparison
            </h3>
            <div className="space-y-2">
              {selectedPolicies.map((pid, i) => {
                const m = currentData.policies[pid];
                if (!m) return null;
                return (
                  <ComparisonBar
                    key={pid}
                    policyId={POLICIES.find((p) => p.id === pid)?.name || pid}
                    value={m.sensitivity}
                    maxValue={1.0}
                    colourIdx={i}
                    label={`${(m.sensitivity * 100).toFixed(1)}%`}
                  />
                );
              })}
            </div>
          </div>

          <div className="rounded-xl bg-card border p-4">
            <h3 className="text-sm font-semibold text-foreground mb-3">
              Cost Efficiency (QALYs / $100k)
            </h3>
            <div className="space-y-2">
              {selectedPolicies.map((pid, i) => {
                const m = currentData.policies[pid];
                if (!m) return null;
                const efficiency = m.qalys_gained / (m.cost_cumulative / 100000 + 0.01);
                return (
                  <ComparisonBar
                    key={pid}
                    policyId={POLICIES.find((p) => p.id === pid)?.name || pid}
                    value={efficiency}
                    maxValue={5}
                    colourIdx={i}
                    label={efficiency.toFixed(2)}
                  />
                );
              })}
            </div>
          </div>
        </div>

        <div className="mt-6">
          <AIInsightsPanel
            feature="Screening Policy Dashboard"
            prompt="Analyze and compare breast cancer screening policies comprehensively. Cover: USPSTF (biennial 50-74), ACS (annual 45+), ACR (annual 40+), and NCCN (risk-stratified) guidelines. Compare sensitivity, specificity, positive predictive value, cancer detection rates, recall rates, false-positive rates, interval cancer rates, and cost per QALY for each policy. Discuss how age, breast density, genetic risk, and race/ethnicity should inform policy selection. Include CISNET modeling data."
            title="AI Policy Analysis"
          />
        </div>
      </div>
    </div>
  );
}
