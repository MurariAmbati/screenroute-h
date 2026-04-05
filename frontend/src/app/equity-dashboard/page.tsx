// made by murari ambati
"use client";

import { useState, useMemo } from "react";
import { AlertTriangle, Zap, Check } from "lucide-react";
import { AIInsightsPanel } from "@/components/ai-insights-panel";

interface PopulationMetric {
  demographic: string;
  group: string;
  screening_rate: number;
  early_detection_rate: number;
  interval_cancer_rate: number;
  recall_rate: number;
  biopsy_rate: number;
  cancer_detection_rate: number;
  stage_distribution: { I: number; II: number; III: number; IV: number };
  population_count: number;
}

const DEMO_METRICS: PopulationMetric[] = [
  { demographic: "Race/Ethnicity", group: "White", screening_rate: 0.74, early_detection_rate: 0.68, interval_cancer_rate: 0.012, recall_rate: 0.10, biopsy_rate: 0.018, cancer_detection_rate: 0.055, stage_distribution: { I: 0.45, II: 0.30, III: 0.18, IV: 0.07 }, population_count: 45000 },
  { demographic: "Race/Ethnicity", group: "Black", screening_rate: 0.68, early_detection_rate: 0.58, interval_cancer_rate: 0.018, recall_rate: 0.12, biopsy_rate: 0.022, cancer_detection_rate: 0.062, stage_distribution: { I: 0.35, II: 0.32, III: 0.23, IV: 0.10 }, population_count: 12000 },
  { demographic: "Race/Ethnicity", group: "Hispanic", screening_rate: 0.62, early_detection_rate: 0.60, interval_cancer_rate: 0.015, recall_rate: 0.11, biopsy_rate: 0.019, cancer_detection_rate: 0.048, stage_distribution: { I: 0.40, II: 0.32, III: 0.20, IV: 0.08 }, population_count: 8500 },
  { demographic: "Race/Ethnicity", group: "Asian", screening_rate: 0.66, early_detection_rate: 0.65, interval_cancer_rate: 0.010, recall_rate: 0.09, biopsy_rate: 0.016, cancer_detection_rate: 0.042, stage_distribution: { I: 0.48, II: 0.28, III: 0.17, IV: 0.07 }, population_count: 6000 },
  { demographic: "Age Group", group: "40-49", screening_rate: 0.58, early_detection_rate: 0.55, interval_cancer_rate: 0.010, recall_rate: 0.14, biopsy_rate: 0.020, cancer_detection_rate: 0.030, stage_distribution: { I: 0.50, II: 0.28, III: 0.16, IV: 0.06 }, population_count: 18000 },
  { demographic: "Age Group", group: "50-59", screening_rate: 0.72, early_detection_rate: 0.65, interval_cancer_rate: 0.012, recall_rate: 0.10, biopsy_rate: 0.018, cancer_detection_rate: 0.048, stage_distribution: { I: 0.44, II: 0.30, III: 0.18, IV: 0.08 }, population_count: 22000 },
  { demographic: "Age Group", group: "60-69", screening_rate: 0.76, early_detection_rate: 0.70, interval_cancer_rate: 0.014, recall_rate: 0.09, biopsy_rate: 0.016, cancer_detection_rate: 0.058, stage_distribution: { I: 0.42, II: 0.32, III: 0.19, IV: 0.07 }, population_count: 20000 },
  { demographic: "Age Group", group: "70-74", screening_rate: 0.65, early_detection_rate: 0.72, interval_cancer_rate: 0.016, recall_rate: 0.08, biopsy_rate: 0.015, cancer_detection_rate: 0.065, stage_distribution: { I: 0.40, II: 0.30, III: 0.20, IV: 0.10 }, population_count: 11500 },
  { demographic: "Density", group: "A - Fatty", screening_rate: 0.70, early_detection_rate: 0.78, interval_cancer_rate: 0.006, recall_rate: 0.06, biopsy_rate: 0.010, cancer_detection_rate: 0.035, stage_distribution: { I: 0.55, II: 0.25, III: 0.14, IV: 0.06 }, population_count: 15000 },
  { demographic: "Density", group: "B - Scattered", screening_rate: 0.72, early_detection_rate: 0.70, interval_cancer_rate: 0.010, recall_rate: 0.09, biopsy_rate: 0.016, cancer_detection_rate: 0.045, stage_distribution: { I: 0.48, II: 0.28, III: 0.17, IV: 0.07 }, population_count: 28000 },
  { demographic: "Density", group: "C - Heterogeneous", screening_rate: 0.71, early_detection_rate: 0.62, interval_cancer_rate: 0.016, recall_rate: 0.12, biopsy_rate: 0.022, cancer_detection_rate: 0.055, stage_distribution: { I: 0.38, II: 0.32, III: 0.22, IV: 0.08 }, population_count: 22000 },
  { demographic: "Density", group: "D - Extreme", screening_rate: 0.68, early_detection_rate: 0.52, interval_cancer_rate: 0.024, recall_rate: 0.16, biopsy_rate: 0.028, cancer_detection_rate: 0.068, stage_distribution: { I: 0.30, II: 0.34, III: 0.26, IV: 0.10 }, population_count: 6500 },
];

type MetricKey = "screening_rate" | "early_detection_rate" | "interval_cancer_rate" | "recall_rate" | "biopsy_rate" | "cancer_detection_rate";

const METRIC_LABELS: Record<MetricKey, string> = {
  screening_rate: "Screening Rate",
  early_detection_rate: "Early Detection",
  interval_cancer_rate: "Interval Cancer",
  recall_rate: "Recall Rate",
  biopsy_rate: "Biopsy Rate",
  cancer_detection_rate: "Cancer Detection",
};

const BAR_COLORS = ["#3b82f6", "#ef4444", "#22c55e", "#eab308", "#a855f7", "#ec4899", "#f97316"];

export default function EquityDashboard() {
  const [metrics] = useState<PopulationMetric[]>(DEMO_METRICS);
  const [selectedDemographic, setSelectedDemographic] = useState<string>("Race/Ethnicity");
  const [selectedMetric, setSelectedMetric] = useState<MetricKey>("screening_rate");

  const demographics = useMemo(
    () => [...new Set(metrics.map((m) => m.demographic))],
    [metrics]
  );

  const filteredMetrics = useMemo(
    () => metrics.filter((m) => m.demographic === selectedDemographic),
    [metrics, selectedDemographic]
  );

  const maxValue = useMemo(
    () => Math.max(...filteredMetrics.map((m) => m[selectedMetric] as number)),
    [filteredMetrics, selectedMetric]
  );

  const equityGap = useMemo(() => {
    const values = filteredMetrics.map((m) => m[selectedMetric] as number);
    return Math.max(...values) - Math.min(...values);
  }, [filteredMetrics, selectedMetric]);

  return (
    <div className="container mx-auto px-4 py-8">
      <div className="max-w-7xl mx-auto">
        <h1 className="text-2xl font-bold mb-1">Health Equity Dashboard</h1>
        <p className="text-gray-500 text-sm mb-6">
          Population-level screening outcomes with equity analysis across demographics
        </p>

        {/* Controls */}
        <div className="flex gap-4 mb-6">
          <div>
            <label className="text-xs text-gray-500 block mb-1">Stratify by</label>
            <div className="flex gap-1">
              {demographics.map((d) => (
                <button
                  key={d}
                  onClick={() => setSelectedDemographic(d)}
                  className={`px-3 py-1.5 text-xs rounded-lg transition-colors ${
                    selectedDemographic === d
                      ? "bg-blue-600"
                      : "bg-gray-100 hover:bg-gray-200"
                  }`}
                >
                  {d}
                </button>
              ))}
            </div>
          </div>
          <div>
            <label className="text-xs text-gray-500 block mb-1">Metric</label>
            <select
              value={selectedMetric}
              onChange={(e) => setSelectedMetric(e.target.value as MetricKey)}
              className="bg-gray-50 border border-gray-200 rounded-lg px-3 py-1.5 text-xs"
            >
              {Object.entries(METRIC_LABELS).map(([key, label]) => (
                <option key={key} value={key}>{label}</option>
              ))}
            </select>
          </div>
        </div>

        {/* Equity gap alert */}
        <div className={`mb-6 p-4 rounded-lg border ${
          equityGap > 0.1
            ? "bg-red-100/20 border-red-200"
            : equityGap > 0.05
            ? "bg-yellow-100/20 border-yellow-800"
            : "bg-green-100/20 border-green-200"
        }`}>
          <div className="flex items-center justify-between">
            <div>
              <h3 className="text-sm font-semibold">
                {equityGap > 0.1 ? <><AlertTriangle className="h-4 w-4 inline" /> Significant</> : equityGap > 0.05 ? <><Zap className="h-4 w-4 inline" /> Moderate</> : <><Check className="h-4 w-4 inline" /> Minimal</>} Equity Gap Detected
              </h3>
              <p className="text-xs text-gray-500 mt-0.5">
                {METRIC_LABELS[selectedMetric]} varies by {(equityGap * 100).toFixed(1)} percentage points across {selectedDemographic.toLowerCase()} groups
              </p>
            </div>
            <div className="text-2xl font-bold">
              {(equityGap * 100).toFixed(1)}%
            </div>
          </div>
        </div>

        <div className="grid grid-cols-12 gap-6">
          {/* Bar chart */}
          <div className="col-span-8">
            <div className="bg-white rounded-lg border border-gray-200 p-6">
              <h3 className="text-sm font-semibold mb-4">
                {METRIC_LABELS[selectedMetric]} by {selectedDemographic}
              </h3>
              <div className="space-y-3">
                {filteredMetrics.map((m, idx) => (
                  <div key={m.group} className="flex items-center gap-3">
                    <div className="w-28 text-xs text-gray-500 text-right truncate">
                      {m.group}
                    </div>
                    <div className="flex-1 h-6 bg-gray-100 rounded overflow-hidden">
                      <div
                        className="h-full rounded transition-all duration-500"
                        style={{
                          width: `${((m[selectedMetric] as number) / Math.max(maxValue * 1.1, 0.01)) * 100}%`,
                          backgroundColor: BAR_COLORS[idx % BAR_COLORS.length],
                        }}
                      />
                    </div>
                    <div className="w-16 text-xs text-right font-medium">
                      {((m[selectedMetric] as number) * 100).toFixed(1)}%
                    </div>
                    <div className="w-16 text-[10px] text-gray-500 text-right">
                      n={m.population_count.toLocaleString()}
                    </div>
                  </div>
                ))}
              </div>
            </div>

            {/* Stage distribution */}
            <div className="mt-4 bg-white rounded-lg border border-gray-200 p-6">
              <h3 className="text-sm font-semibold mb-4">Stage Distribution at Diagnosis</h3>
              <div className="space-y-3">
                {filteredMetrics.map((m) => (
                  <div key={m.group} className="flex items-center gap-3">
                    <div className="w-28 text-xs text-gray-500 text-right truncate">
                      {m.group}
                    </div>
                    <div className="flex-1 h-6 flex rounded overflow-hidden">
                      {(Object.entries(m.stage_distribution) as [string, number][]).map(([stage, pct]) => {
                        const stageColors: Record<string, string> = {
                          I: "#22c55e", II: "#eab308", III: "#f97316", IV: "#ef4444",
                        };
                        return (
                          <div
                            key={stage}
                            className="h-full"
                            style={{
                              width: `${pct * 100}%`,
                              backgroundColor: stageColors[stage],
                            }}
                            title={`Stage ${stage}: ${(pct * 100).toFixed(0)}%`}
                          />
                        );
                      })}
                    </div>
                    <div className="w-16 text-xs text-right">
                      <span className="text-green-600">{(m.stage_distribution.I * 100).toFixed(0)}%</span> I
                    </div>
                  </div>
                ))}
              </div>
              <div className="flex justify-center gap-4 mt-4 text-[10px] text-gray-500">
                {[
                  { label: "Stage I", color: "#22c55e" },
                  { label: "Stage II", color: "#eab308" },
                  { label: "Stage III", color: "#f97316" },
                  { label: "Stage IV", color: "#ef4444" },
                ].map(({ label, color }) => (
                  <div key={label} className="flex items-center gap-1">
                    <div className="w-2.5 h-2.5 rounded-sm" style={{ backgroundColor: color }} />
                    {label}
                  </div>
                ))}
              </div>
            </div>
          </div>

          {/* Side panel */}
          <div className="col-span-4 space-y-4">
            {/* All metrics table */}
            <div className="bg-white rounded-lg border border-gray-200 p-4">
              <h3 className="text-xs font-semibold text-gray-500 uppercase mb-3">
                All Metrics Comparison
              </h3>
              <div className="overflow-x-auto">
                <table className="w-full text-xs">
                  <thead>
                    <tr className="text-gray-500">
                      <th className="text-left py-1">Group</th>
                      {Object.values(METRIC_LABELS).map((label) => (
                        <th key={label} className="text-right py-1 px-1" title={label}>
                          {label.slice(0, 4)}
                        </th>
                      ))}
                    </tr>
                  </thead>
                  <tbody>
                    {filteredMetrics.map((m) => (
                      <tr key={m.group} className="border-t border-gray-200">
                        <td className="py-1.5 truncate max-w-[60px]">{m.group}</td>
                        {(Object.keys(METRIC_LABELS) as MetricKey[]).map((key) => (
                          <td key={key} className="text-right py-1.5 px-1">
                            {((m[key] as number) * 100).toFixed(1)}
                          </td>
                        ))}
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            </div>

            {/* Equity gaps */}
            <div className="bg-white rounded-lg border border-gray-200 p-4">
              <h3 className="text-xs font-semibold text-gray-500 uppercase mb-3">
                Equity Gaps ({selectedDemographic})
              </h3>
              <div className="space-y-2">
                {(Object.entries(METRIC_LABELS) as [MetricKey, string][]).map(([key, label]) => {
                  const values = filteredMetrics.map((m) => m[key] as number);
                  const gap = Math.max(...values) - Math.min(...values);
                  const gapColor = gap > 0.1 ? "text-red-600" : gap > 0.05 ? "text-yellow-600" : "text-green-600";
                  return (
                    <div key={key} className="flex items-center justify-between text-xs">
                      <span className="text-gray-500">{label}</span>
                      <span className={`font-medium ${gapColor}`}>
                        {(gap * 100).toFixed(1)}pp
                      </span>
                    </div>
                  );
                })}
              </div>
            </div>

            {/* Recommendations */}
            <div className="bg-white rounded-lg border border-gray-200 p-4">
              <h3 className="text-xs font-semibold text-gray-500 uppercase mb-3">
                Equity Recommendations
              </h3>
              <div className="space-y-2 text-xs text-gray-600">
                {equityGap > 0.1 && (
                  <div className="p-2 bg-red-100/20 rounded border border-red-200">
                    <strong className="text-red-600">Priority:</strong> Address {(equityGap * 100).toFixed(0)}pp gap 
                    in {METRIC_LABELS[selectedMetric].toLowerCase()} with targeted outreach
                  </div>
                )}
                <div className="p-2 bg-gray-100 rounded">
                  Consider mobile screening units in underserved areas to improve access
                </div>
                <div className="p-2 bg-gray-100 rounded">
                  Implement patient navigation programs for groups with lower follow-up rates
                </div>
              </div>
            </div>
          </div>
        </div>

        <div className="mt-6">
          <AIInsightsPanel
            feature="Health Equity Dashboard"
            prompt="Analyze health equity in breast cancer screening comprehensively. Cover: screening rate disparities by race/ethnicity (Black, Hispanic, Asian, AIAN populations), socioeconomic barriers (insurance status, income, education), geographic access issues (mammography deserts, travel distance), cultural and linguistic barriers, disparities in follow-up after abnormal results, stage-at-diagnosis inequities, mortality gap analysis, and evidence-based interventions (patient navigation, community health workers, mobile mammography, culturally tailored outreach). Include data from SEER and NHIS."
            title="AI Equity Analysis"
          />
        </div>
      </div>
    </div>
  );
}
