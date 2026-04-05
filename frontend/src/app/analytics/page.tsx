// made by murari ambati
"use client";

import React, { useState } from "react";
import { AIInsightsPanel } from "@/components/ai-insights-panel";

interface CohortMetric {
  cohort: string;
  size: number;
  avgRisk: number;
  screeningAdherence: number;
  cancersDetected: number;
  falsePositiveRate: number;
  stageIRate: number;
  qalys: number;
  costPerPatient: number;
}

const MOCK_COHORTS: CohortMetric[] = [
  { cohort: "All Patients", size: 12400, avgRisk: 0.14, screeningAdherence: 0.68, cancersDetected: 87, falsePositiveRate: 0.094, stageIRate: 0.62, qalys: 24800, costPerPatient: 420 },
  { cohort: "High Risk (≥20%)", size: 2100, avgRisk: 0.32, screeningAdherence: 0.78, cancersDetected: 42, falsePositiveRate: 0.12, stageIRate: 0.71, qalys: 3780, costPerPatient: 890 },
  { cohort: "Average Risk", size: 8400, avgRisk: 0.11, screeningAdherence: 0.65, cancersDetected: 38, falsePositiveRate: 0.088, stageIRate: 0.58, qalys: 17640, costPerPatient: 320 },
  { cohort: "Dense Breasts (C/D)", size: 5200, avgRisk: 0.17, screeningAdherence: 0.71, cancersDetected: 48, falsePositiveRate: 0.11, stageIRate: 0.60, qalys: 10400, costPerPatient: 560 },
  { cohort: "BRCA+ Carriers", size: 310, avgRisk: 0.55, screeningAdherence: 0.89, cancersDetected: 18, falsePositiveRate: 0.15, stageIRate: 0.78, qalys: 527, costPerPatient: 1450 },
  { cohort: "Age 40-49", size: 3200, avgRisk: 0.09, screeningAdherence: 0.55, cancersDetected: 14, falsePositiveRate: 0.10, stageIRate: 0.64, qalys: 7040, costPerPatient: 280 },
  { cohort: "Age 50-74", size: 7800, avgRisk: 0.16, screeningAdherence: 0.72, cancersDetected: 62, falsePositiveRate: 0.09, stageIRate: 0.61, qalys: 14820, costPerPatient: 480 },
  { cohort: "Underserved", size: 1900, avgRisk: 0.13, screeningAdherence: 0.42, cancersDetected: 11, falsePositiveRate: 0.07, stageIRate: 0.45, qalys: 3230, costPerPatient: 210 },
];

const KPIs = [
  { label: "Total Patients", value: "12,400", change: "+8.2%", positive: true },
  { label: "Active Screening", value: "8,432", change: "+12.1%", positive: true },
  { label: "Mean 5Y Risk", value: "14.2%", change: "-0.3%", positive: true },
  { label: "Stage I Detection", value: "62%", change: "+4.1%", positive: true },
  { label: "Screening Adherence", value: "68%", change: "+2.8%", positive: true },
  { label: "Model AUC-ROC", value: "0.847", change: "+0.012", positive: true },
  { label: "Cost per QALY", value: "$42,100", change: "-$3,200", positive: true },
  { label: "Active Alerts", value: "7", change: "+3", positive: false },
];

export default function AnalyticsDashboardPage() {
  const [timeRange, setTimeRange] = useState("30d");
  const [selectedCohort, setSelectedCohort] = useState("All Patients");

  return (
    <div className="container mx-auto px-4 py-8">
      <div className="max-w-7xl mx-auto">
        <div className="flex justify-between items-center mb-6">
          <div>
            <h1 className="text-2xl font-bold">Analytics Dashboard</h1>
            <p className="text-gray-500">Population-level screening analytics and outcome tracking</p>
          </div>
          <div className="flex gap-2">
            {["7d", "30d", "90d", "1y", "all"].map((r) => (
              <button
                key={r}
                onClick={() => setTimeRange(r)}
                className={`px-3 py-1.5 rounded text-sm ${
                  timeRange === r ? "bg-blue-600 text-white" : "bg-white border"
                }`}
              >
                {r}
              </button>
            ))}
          </div>
        </div>

        {/* KPIs */}
        <div className="grid grid-cols-4 gap-4 mb-6">
          {KPIs.map((kpi) => (
            <div key={kpi.label} className="bg-white rounded-xl shadow p-4">
              <div className="text-sm text-gray-500">{kpi.label}</div>
              <div className="text-2xl font-bold mt-1">{kpi.value}</div>
              <div className={`text-xs mt-1 ${kpi.positive ? "text-green-600" : "text-red-600"}`}>
                {kpi.change} from previous period
              </div>
            </div>
          ))}
        </div>

        {/* Model Performance Panel */}
        <div className="grid grid-cols-3 gap-6 mb-6">
          <div className="bg-white rounded-xl shadow p-6">
            <h3 className="text-lg font-semibold mb-4">Risk Model Performance</h3>
            <div className="space-y-3">
              {[
                { metric: "AUC-ROC", value: 0.847, target: 0.85, color: "blue" },
                { metric: "AUC-PR", value: 0.312, target: 0.30, color: "green" },
                { metric: "ECE", value: 0.042, target: 0.05, color: "green" },
                { metric: "Brier Score", value: 0.089, target: 0.10, color: "green" },
                { metric: "Sensitivity", value: 0.824, target: 0.80, color: "green" },
                { metric: "Specificity", value: 0.912, target: 0.90, color: "green" },
              ].map((m) => (
                <div key={m.metric}>
                  <div className="flex justify-between text-sm mb-1">
                    <span>{m.metric}</span>
                    <span className="font-medium">{m.value.toFixed(3)}</span>
                  </div>
                  <div className="w-full bg-gray-100 rounded-full h-2">
                    <div
                      className={`bg-${m.color}-500 rounded-full h-2`}
                      style={{ width: `${Math.min(m.value / (m.target * 1.2), 1) * 100}%` }}
                    />
                  </div>
                </div>
              ))}
            </div>
          </div>

          <div className="bg-white rounded-xl shadow p-6">
            <h3 className="text-lg font-semibold mb-4">Screening Outcomes</h3>
            <div className="space-y-4">
              {[
                { label: "Cancers Detected (YTD)", value: "87", sub: "7.0 per 1,000 screened" },
                { label: "Stage I at Detection", value: "62%", sub: "Target: 65%" },
                { label: "False Positive Rate", value: "9.4%", sub: "Below 10% target" },
                { label: "Biopsy Rate", value: "2.1%", sub: "4.2% PPV" },
                { label: "Recall Rate", value: "11.2%", sub: "Within ACR guidelines" },
                { label: "Cancer Interval Rate", value: "0.8/1000", sub: "Below threshold" },
              ].map((item) => (
                <div key={item.label} className="flex justify-between items-start">
                  <div>
                    <div className="text-sm font-medium">{item.label}</div>
                    <div className="text-xs text-gray-400">{item.sub}</div>
                  </div>
                  <span className="font-bold">{item.value}</span>
                </div>
              ))}
            </div>
          </div>

          <div className="bg-white rounded-xl shadow p-6">
            <h3 className="text-lg font-semibold mb-4">System Health</h3>
            <div className="space-y-3">
              {[
                { name: "API Server", status: "healthy", latency: "42ms" },
                { name: "ML Inference", status: "healthy", latency: "128ms" },
                { name: "Database", status: "healthy", latency: "3ms" },
                { name: "FHIR Server", status: "healthy", latency: "89ms" },
                { name: "PACS/DICOM", status: "degraded", latency: "520ms" },
                { name: "Celery Workers", status: "healthy", latency: "—" },
                { name: "Redis Cache", status: "healthy", latency: "1ms" },
              ].map((s) => (
                <div key={s.name} className="flex items-center justify-between">
                  <div className="flex items-center gap-2">
                    <div className={`w-2 h-2 rounded-full ${
                      s.status === "healthy" ? "bg-green-500" : "bg-yellow-500"
                    }`} />
                    <span className="text-sm">{s.name}</span>
                  </div>
                  <span className="text-xs text-gray-400">{s.latency}</span>
                </div>
              ))}
            </div>
          </div>
        </div>

        {/* Cohort Analysis Table */}
        <div className="bg-white rounded-xl shadow overflow-hidden">
          <div className="p-4 border-b">
            <h3 className="text-lg font-semibold">Cohort Analysis</h3>
          </div>
          <table className="w-full text-sm">
            <thead>
              <tr className="bg-gray-50">
                <th className="text-left px-4 py-2 font-medium">Cohort</th>
                <th className="text-right px-4 py-2 font-medium">Size</th>
                <th className="text-right px-4 py-2 font-medium">Avg Risk</th>
                <th className="text-right px-4 py-2 font-medium">Adherence</th>
                <th className="text-right px-4 py-2 font-medium">Cancers</th>
                <th className="text-right px-4 py-2 font-medium">FP Rate</th>
                <th className="text-right px-4 py-2 font-medium">Stage I%</th>
                <th className="text-right px-4 py-2 font-medium">QALYs</th>
                <th className="text-right px-4 py-2 font-medium">$/Patient</th>
              </tr>
            </thead>
            <tbody>
              {MOCK_COHORTS.map((row) => (
                <tr
                  key={row.cohort}
                  className={`border-t cursor-pointer hover:bg-gray-50 ${
                    selectedCohort === row.cohort ? "bg-blue-50" : ""
                  }`}
                  onClick={() => setSelectedCohort(row.cohort)}
                >
                  <td className="px-4 py-2 font-medium">{row.cohort}</td>
                  <td className="px-4 py-2 text-right">{row.size.toLocaleString()}</td>
                  <td className="px-4 py-2 text-right">{(row.avgRisk * 100).toFixed(1)}%</td>
                  <td className="px-4 py-2 text-right">
                    <span className={row.screeningAdherence < 0.5 ? "text-red-600" : ""}>
                      {(row.screeningAdherence * 100).toFixed(0)}%
                    </span>
                  </td>
                  <td className="px-4 py-2 text-right">{row.cancersDetected}</td>
                  <td className="px-4 py-2 text-right">{(row.falsePositiveRate * 100).toFixed(1)}%</td>
                  <td className="px-4 py-2 text-right">{(row.stageIRate * 100).toFixed(0)}%</td>
                  <td className="px-4 py-2 text-right">{row.qalys.toLocaleString()}</td>
                  <td className="px-4 py-2 text-right">${row.costPerPatient}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>

        <AIInsightsPanel
          feature="Analytics Dashboard"
          prompt="Analyze the screening program analytics for a cohort of 12,400 patients. Include: 1) Key performance indicators analysis (sensitivity, specificity, PPV, cancer detection rate), 2) Cost-effectiveness analysis per screening modality, 3) Quality metrics benchmarking against HEDIS measures, 4) Cohort stratification insights for high-risk vs average-risk populations, 5) Recommendations for improving screening adherence from 68% to target 80%, 6) False positive reduction strategies. Provide specific statistics and evidence-based recommendations."
          title="AI Analytics Insights"
        />
      </div>
    </div>
  );
}
