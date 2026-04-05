// made by murari ambati
"use client";

import React, { useState } from "react";
import { AIInsightsPanel } from "@/components/ai-insights-panel";

interface WhatIfScenario {
  id: string;
  name: string;
  description: string;
  params: Record<string, number | string>;
}

const PRESET_SCENARIOS: WhatIfScenario[] = [
  {
    id: "early_start",
    name: "Start Screening at 40",
    description: "What if screening began at age 40 instead of 50?",
    params: { startAge: 40, endAge: 74, interval: 12, modality: "mammography" },
  },
  {
    id: "supplemental_mri",
    name: "Add Supplemental MRI",
    description: "What if MRI supplemental screening were added for dense breasts?",
    params: { startAge: 40, endAge: 74, interval: 12, modality: "mammo_plus_mri" },
  },
  {
    id: "risk_adaptive",
    name: "Risk-Adaptive Policy",
    description: "What if intervals were personalized by risk level?",
    params: { startAge: 40, endAge: 74, interval: "risk_adaptive", modality: "mammography" },
  },
  {
    id: "no_screening",
    name: "No Screening (Baseline)",
    description: "What would happen without any organized screening?",
    params: { startAge: 0, endAge: 0, interval: 0, modality: "none" },
  },
];

interface OutcomeResult {
  scenario: string;
  cancersDetected: number;
  stageIPercent: number;
  falsePositives: number;
  biopsies: number;
  overdiagnosis: number;
  radiationDose: number;
  qalys: number;
  cost: number;
  mortalityReduction: number;
}

const MOCK_OUTCOMES: OutcomeResult[] = [
  { scenario: "Start Screening at 40", cancersDetected: 142, stageIPercent: 68, falsePositives: 487, biopsies: 89, overdiagnosis: 12, radiationDose: 34, qalys: 2840, cost: 248000, mortalityReduction: 25 },
  { scenario: "Add Supplemental MRI", cancersDetected: 168, stageIPercent: 75, falsePositives: 612, biopsies: 121, overdiagnosis: 18, radiationDose: 28, qalys: 3120, cost: 425000, mortalityReduction: 32 },
  { scenario: "Risk-Adaptive Policy", cancersDetected: 155, stageIPercent: 72, falsePositives: 318, biopsies: 62, overdiagnosis: 8, radiationDose: 22, qalys: 3050, cost: 195000, mortalityReduction: 28 },
  { scenario: "No Screening (Baseline)", cancersDetected: 0, stageIPercent: 35, falsePositives: 0, biopsies: 0, overdiagnosis: 0, radiationDose: 0, qalys: 2100, cost: 0, mortalityReduction: 0 },
];

export default function WhatIfExplorerPage() {
  const [selectedScenarios, setSelectedScenarios] = useState<string[]>(["early_start", "risk_adaptive"]);
  const [customScenario, setCustomScenario] = useState({
    startAge: 45,
    endAge: 74,
    interval: 18,
    modality: "mammography",
    populationSize: 10000,
    yearsFollowUp: 20,
  });
  const [showResults, setShowResults] = useState(true);

  const toggleScenario = (id: string) => {
    setSelectedScenarios((prev) =>
      prev.includes(id) ? prev.filter((s) => s !== id) : [...prev, id]
    );
  };

  return (
    <div className="container mx-auto px-4 py-8">
      <div className="max-w-7xl mx-auto">
        <h1 className="text-2xl font-bold mb-2">Counterfactual &quot;What-If&quot; Explorer</h1>
        <p className="text-gray-500 mb-6">Compare screening policy scenarios with simulated outcomes</p>

        <div className="grid grid-cols-3 gap-6">
          {/* Scenario Selection */}
          <div className="col-span-1">
            <h3 className="text-lg font-semibold mb-4">Preset Scenarios</h3>
            <div className="space-y-2 mb-6">
              {PRESET_SCENARIOS.map((s) => (
                <label
                  key={s.id}
                  className={`block p-3 rounded-lg border cursor-pointer ${
                    selectedScenarios.includes(s.id) ? "border-blue-500 bg-blue-50" : "border-gray-200 bg-white"
                  }`}
                >
                  <div className="flex items-start gap-2">
                    <input
                      type="checkbox"
                      checked={selectedScenarios.includes(s.id)}
                      onChange={() => toggleScenario(s.id)}
                      className="mt-1"
                    />
                    <div>
                      <div className="font-medium text-sm">{s.name}</div>
                      <div className="text-xs text-gray-500">{s.description}</div>
                    </div>
                  </div>
                </label>
              ))}
            </div>

            <h3 className="text-lg font-semibold mb-4">Custom Scenario</h3>
            <div className="bg-white rounded-lg border p-4 space-y-3">
              <div>
                <label className="block text-xs font-medium mb-1">Start Age</label>
                <input type="number" min="30" max="70" className="w-full border rounded px-2 py-1 text-sm"
                  value={customScenario.startAge}
                  onChange={(e) => setCustomScenario({ ...customScenario, startAge: Number(e.target.value) })} />
              </div>
              <div>
                <label className="block text-xs font-medium mb-1">End Age</label>
                <input type="number" min="50" max="85" className="w-full border rounded px-2 py-1 text-sm"
                  value={customScenario.endAge}
                  onChange={(e) => setCustomScenario({ ...customScenario, endAge: Number(e.target.value) })} />
              </div>
              <div>
                <label className="block text-xs font-medium mb-1">Interval (months)</label>
                <input type="number" min="6" max="36" className="w-full border rounded px-2 py-1 text-sm"
                  value={customScenario.interval}
                  onChange={(e) => setCustomScenario({ ...customScenario, interval: Number(e.target.value) })} />
              </div>
              <div>
                <label className="block text-xs font-medium mb-1">Modality</label>
                <select className="w-full border rounded px-2 py-1 text-sm"
                  value={customScenario.modality}
                  onChange={(e) => setCustomScenario({ ...customScenario, modality: e.target.value })}>
                  <option value="mammography">Mammography</option>
                  <option value="mammo_plus_mri">Mammography + MRI</option>
                  <option value="tomosynthesis">Tomosynthesis (3D)</option>
                  <option value="contrast_enhanced">Contrast-Enhanced Mammography</option>
                </select>
              </div>
              <div>
                <label className="block text-xs font-medium mb-1">Population Size</label>
                <input type="number" min="100" max="100000" className="w-full border rounded px-2 py-1 text-sm"
                  value={customScenario.populationSize}
                  onChange={(e) => setCustomScenario({ ...customScenario, populationSize: Number(e.target.value) })} />
              </div>
              <button
                onClick={() => setShowResults(true)}
                className="w-full py-2 bg-blue-600 text-white rounded-lg text-sm"
              >
                Run Simulation
              </button>
            </div>
          </div>

          {/* Results */}
          <div className="col-span-2">
            {showResults && (
              <>
                <h3 className="text-lg font-semibold mb-4">Simulation Results Comparison</h3>
                <div className="bg-white rounded-xl shadow overflow-x-auto mb-6">
                  <table className="w-full text-sm">
                    <thead>
                      <tr className="bg-gray-50">
                        <th className="text-left px-3 py-2 font-medium">Metric</th>
                        {MOCK_OUTCOMES.map((o) => (
                          <th key={o.scenario} className="text-right px-3 py-2 font-medium">{o.scenario}</th>
                        ))}
                      </tr>
                    </thead>
                    <tbody>
                      {[
                        { key: "cancersDetected", label: "Cancers Detected" },
                        { key: "stageIPercent", label: "Stage I (%)" },
                        { key: "falsePositives", label: "False Positives" },
                        { key: "biopsies", label: "Biopsies" },
                        { key: "overdiagnosis", label: "Overdiagnosis" },
                        { key: "qalys", label: "QALYs" },
                        { key: "mortalityReduction", label: "Mortality Reduction (%)" },
                        { key: "cost", label: "Total Cost ($)" },
                      ].map((metric) => (
                        <tr key={metric.key} className="border-t">
                          <td className="px-3 py-2 font-medium">{metric.label}</td>
                          {MOCK_OUTCOMES.map((o) => (
                            <td key={o.scenario} className="px-3 py-2 text-right">
                              {metric.key === "cost"
                                ? `$${((o as any)[metric.key] as number).toLocaleString()}`
                                : (o as any)[metric.key]}
                            </td>
                          ))}
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </div>

                {/* Visual bar comparison */}
                <div className="grid grid-cols-2 gap-4">
                  {["qalys", "mortalityReduction", "falsePositives", "cost"].map((metric) => {
                    const maxVal = Math.max(...MOCK_OUTCOMES.map((o) => (o as any)[metric]));
                    return (
                      <div key={metric} className="bg-white rounded-xl shadow p-4">
                        <h4 className="text-sm font-semibold mb-3 capitalize">{metric.replace(/([A-Z])/g, " $1")}</h4>
                        <div className="space-y-2">
                          {MOCK_OUTCOMES.filter((o) => (o as any)[metric] > 0).map((o) => (
                            <div key={o.scenario}>
                              <div className="flex justify-between text-xs mb-1">
                                <span className="truncate">{o.scenario}</span>
                                <span>
                                  {metric === "cost" ? `$${((o as any)[metric]).toLocaleString()}` : (o as any)[metric]}
                                </span>
                              </div>
                              <div className="w-full bg-gray-100 rounded-full h-3">
                                <div
                                  className="bg-blue-500 rounded-full h-3"
                                  style={{ width: `${((o as any)[metric] / maxVal) * 100}%` }}
                                />
                              </div>
                            </div>
                          ))}
                        </div>
                      </div>
                    );
                  })}
                </div>
              </>
            )}
          </div>
        </div>

        <div className="mt-6">
          <AIInsightsPanel
            feature="What-If Scenario Explorer"
            prompt="Provide detailed analysis of what-if scenarios for breast cancer screening policy. Compare outcomes of: annual vs biennial mammography, age-based vs risk-based initiation, supplemental MRI for dense breasts, and cost-effectiveness of different screening intervals. Include QALYs, mortality reduction estimates, false-positive rates, and overdiagnosis rates from CISNET models and clinical trial evidence."
            title="AI Scenario Analysis"
          />
        </div>
      </div>
    </div>
  );
}
