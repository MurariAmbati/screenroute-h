// made by murari ambati
"use client";

import React, { useState } from "react";
import { AIInsightsPanel } from "@/components/ai-insights-panel";

interface EquityMetric {
  group: string;
  screeningRate: number;
  detectionRate: number;
  stageIRate: number;
  falsePositiveRate: number;
  accessScore: number;
}

const MOCK_EQUITY_DATA: EquityMetric[] = [
  { group: "White", screeningRate: 0.72, detectionRate: 0.006, stageIRate: 0.65, falsePositiveRate: 0.09, accessScore: 0.85 },
  { group: "Black", screeningRate: 0.63, detectionRate: 0.007, stageIRate: 0.52, falsePositiveRate: 0.12, accessScore: 0.68 },
  { group: "Hispanic", screeningRate: 0.58, detectionRate: 0.005, stageIRate: 0.58, falsePositiveRate: 0.10, accessScore: 0.62 },
  { group: "Asian", screeningRate: 0.66, detectionRate: 0.005, stageIRate: 0.63, falsePositiveRate: 0.11, accessScore: 0.75 },
  { group: "AI/AN", screeningRate: 0.48, detectionRate: 0.004, stageIRate: 0.45, falsePositiveRate: 0.08, accessScore: 0.42 },
];

const DISPARITY_ALERTS = [
  {
    severity: "high",
    message: "Black women have 20% higher breast cancer mortality despite similar incidence — late-stage detection disparity.",
    metric: "stage_at_detection",
  },
  {
    severity: "high",
    message: "AI/AN populations show 33% lower screening rates — access barrier identified.",
    metric: "screening_rate",
  },
  {
    severity: "medium",
    message: "Hispanic women are underrepresented in genetic testing referrals (3.2% vs 12% expected).",
    metric: "genetic_testing",
  },
  {
    severity: "low",
    message: "False positive rates are 33% higher in Black women — density-adjusted calibration recommended.",
    metric: "false_positive_rate",
  },
];

export default function EquityDashboardPage() {
  const [selectedMetric, setSelectedMetric] = useState("screeningRate");
  const [policyMode, setPolicyMode] = useState("standard");

  return (
    <div className="container mx-auto px-4 py-8">
      <div className="max-w-7xl mx-auto">
        <div className="flex justify-between items-center mb-6">
          <div>
            <h1 className="text-2xl font-bold">Health Equity Dashboard</h1>
            <p className="text-gray-500">Screening disparity analysis and equity-constrained policy evaluation</p>
          </div>
          <select
            value={policyMode}
            onChange={(e) => setPolicyMode(e.target.value)}
            className="border rounded-lg px-3 py-2"
          >
            <option value="standard">Standard Policy</option>
            <option value="equity_constrained">Equity-Constrained Policy</option>
            <option value="counterfactual">Counterfactual (Equal Access)</option>
          </select>
        </div>

        {/* Disparity Alerts */}
        <div className="mb-6 space-y-2">
          {DISPARITY_ALERTS.map((alert, i) => (
            <div
              key={i}
              className={`flex items-start gap-3 p-3 rounded-lg border ${
                alert.severity === "high"
                  ? "bg-red-50 border-red-200"
                  : alert.severity === "medium"
                  ? "bg-yellow-50 border-yellow-200"
                  : "bg-blue-50 border-blue-200"
              }`}
            >
              <span className="text-lg">
                {alert.severity === "high" ? <span className="inline-block w-3 h-3 rounded-full bg-red-500" /> : alert.severity === "medium" ? <span className="inline-block w-3 h-3 rounded-full bg-yellow-500" /> : <span className="inline-block w-3 h-3 rounded-full bg-blue-500" />}
              </span>
              <p className="text-sm">{alert.message}</p>
            </div>
          ))}
        </div>

        {/* Metric Selector */}
        <div className="flex gap-2 mb-6">
          {[
            { key: "screeningRate", label: "Screening Rate" },
            { key: "detectionRate", label: "Detection Rate" },
            { key: "stageIRate", label: "Stage I %" },
            { key: "falsePositiveRate", label: "False Positive Rate" },
            { key: "accessScore", label: "Access Score" },
          ].map((m) => (
            <button
              key={m.key}
              onClick={() => setSelectedMetric(m.key)}
              className={`px-4 py-2 rounded-lg text-sm ${
                selectedMetric === m.key ? "bg-blue-600 text-white" : "bg-white border"
              }`}
            >
              {m.label}
            </button>
          ))}
        </div>

        {/* Equity Table */}
        <div className="bg-white rounded-xl shadow overflow-hidden mb-6">
          <table className="w-full">
            <thead>
              <tr className="bg-gray-50">
                <th className="text-left px-4 py-3 text-sm font-medium">Population Group</th>
                <th className="text-right px-4 py-3 text-sm font-medium">Screening Rate</th>
                <th className="text-right px-4 py-3 text-sm font-medium">Detection Rate</th>
                <th className="text-right px-4 py-3 text-sm font-medium">Stage I %</th>
                <th className="text-right px-4 py-3 text-sm font-medium">FP Rate</th>
                <th className="text-right px-4 py-3 text-sm font-medium">Access Score</th>
                <th className="text-center px-4 py-3 text-sm font-medium">Disparity Flag</th>
              </tr>
            </thead>
            <tbody>
              {MOCK_EQUITY_DATA.map((row) => {
                const maxScreening = Math.max(...MOCK_EQUITY_DATA.map((d) => d.screeningRate));
                const disparity = maxScreening - row.screeningRate > 0.1;
                return (
                  <tr key={row.group} className="border-t">
                    <td className="px-4 py-3 font-medium">{row.group}</td>
                    <td className="px-4 py-3 text-right">{(row.screeningRate * 100).toFixed(1)}%</td>
                    <td className="px-4 py-3 text-right">{(row.detectionRate * 100).toFixed(2)}%</td>
                    <td className="px-4 py-3 text-right">{(row.stageIRate * 100).toFixed(1)}%</td>
                    <td className="px-4 py-3 text-right">{(row.falsePositiveRate * 100).toFixed(1)}%</td>
                    <td className="px-4 py-3 text-right">{(row.accessScore * 100).toFixed(0)}</td>
                    <td className="px-4 py-3 text-center">
                      {disparity && (
                        <span className="inline-block w-2 h-2 rounded-full bg-red-500" title="Significant disparity" />
                      )}
                    </td>
                  </tr>
                );
              })}
            </tbody>
          </table>
        </div>

        {/* Bar Chart Visualization */}
        <div className="grid grid-cols-2 gap-6">
          <div className="bg-white rounded-xl shadow p-6">
            <h3 className="text-lg font-semibold mb-4">
              {selectedMetric.replace(/([A-Z])/g, " $1")} by Group
            </h3>
            <div className="space-y-3">
              {MOCK_EQUITY_DATA.map((row) => {
                const value = (row as any)[selectedMetric] as number;
                const maxVal = Math.max(...MOCK_EQUITY_DATA.map((d) => (d as any)[selectedMetric]));
                const pct = (value / maxVal) * 100;
                return (
                  <div key={row.group}>
                    <div className="flex justify-between text-sm mb-1">
                      <span>{row.group}</span>
                      <span>{(value * 100).toFixed(1)}%</span>
                    </div>
                    <div className="w-full bg-gray-100 rounded-full h-4">
                      <div
                        className="bg-blue-500 rounded-full h-4 transition-all"
                        style={{ width: `${pct}%` }}
                      />
                    </div>
                  </div>
                );
              })}
            </div>
          </div>

          <div className="bg-white rounded-xl shadow p-6">
            <h3 className="text-lg font-semibold mb-4">Policy Impact Analysis</h3>
            <div className="space-y-4">
              <div className="p-3 bg-gray-50 rounded">
                <div className="text-sm font-medium">Gini Coefficient (Screening Access)</div>
                <div className="text-2xl font-bold text-orange-600">0.18</div>
                <div className="text-xs text-gray-500">Lower is more equitable (0 = perfect equality)</div>
              </div>
              <div className="p-3 bg-gray-50 rounded">
                <div className="text-sm font-medium">Max Disparity Gap</div>
                <div className="text-2xl font-bold text-red-600">24.0%</div>
                <div className="text-xs text-gray-500">Between White (72%) and AI/AN (48%)</div>
              </div>
              <div className="p-3 bg-gray-50 rounded">
                <div className="text-sm font-medium">Equity-Adjusted QALY Impact</div>
                <div className="text-2xl font-bold text-green-600">+1,240</div>
                <div className="text-xs text-gray-500">Additional QALYs with equity-constrained policy</div>
              </div>
              <div className="p-3 bg-gray-50 rounded">
                <div className="text-sm font-medium">Mortality Gap Reduction</div>
                <div className="text-2xl font-bold text-blue-600">-38%</div>
                <div className="text-xs text-gray-500">Projected with equity-constrained screening</div>
              </div>
            </div>
          </div>
        </div>

        <AIInsightsPanel
          feature="Equity Analysis"
          prompt="Analyze breast cancer screening equity and health disparities in detail. Include: 1) Screening disparities by race/ethnicity (White 73%, Black 69%, Hispanic 64%, Asian 62%, AI/AN 55% mammography rates - BRFSS 2022), 2) Mortality disparities (Black women 40% higher mortality despite similar incidence), 3) Social determinants of health impact on screening access (insurance status, distance to facility, language barriers), 4) Structural barriers analysis (historical redlining correlation with screening facility density), 5) Equity-constrained policy optimization (how ScreenRoute allocates resources to close gaps), 6) Evidence-based interventions (patient navigation programs: +15% adherence, community health workers, mobile mammography). Include ACS data on racial disparities and Healthy People 2030 targets."
          title="AI Equity Analysis"
        />
      </div>
    </div>
  );
}
