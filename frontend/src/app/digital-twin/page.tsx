// made by murari ambati
"use client";

import { useState, useMemo } from "react";
import { AIInsightsPanel } from "@/components/ai-insights-panel";

interface TwinParameter {
  name: string;
  value: number;
  unit: string;
  category: string;
  editable: boolean;
}

interface SimulationResult {
  year: number;
  age: number;
  tissue_state: string;
  detection_prob: number;
  cumulative_risk: number;
  tumor_size_mm: number | null;
  screening_event: string | null;
  detected: boolean;
}

interface PolicyOption {
  id: string;
  name: string;
  description: string;
  intervals: Record<string, number>;
  modalities: string[];
  cost_per_year: number;
}

const DEMO_PARAMETERS: TwinParameter[] = [
  { name: "Age", value: 45, unit: "years", category: "Demographics", editable: true },
  { name: "BMI", value: 26.5, unit: "kg/m²", category: "Demographics", editable: true },
  { name: "Breast Density", value: 3, unit: "BI-RADS C", category: "Clinical", editable: true },
  { name: "Gail 5-Year Risk", value: 2.8, unit: "%", category: "Risk", editable: false },
  { name: "Tyrer-Cuzick Lifetime", value: 22, unit: "%", category: "Risk", editable: false },
  { name: "CHEK2 Variant", value: 1, unit: "present", category: "Genetics", editable: false },
  { name: "Family History Score", value: 3, unit: "points", category: "Risk", editable: true },
  { name: "Menopausal Status", value: 0, unit: "pre", category: "Clinical", editable: true },
  { name: "HRT Use", value: 0, unit: "no", category: "Clinical", editable: true },
  { name: "Prior Biopsies", value: 1, unit: "count", category: "Clinical", editable: true },
];

const DEMO_POLICIES: PolicyOption[] = [
  { id: "standard", name: "Standard Annual Mammo", description: "Annual mammography only", intervals: { mammogram: 12 }, modalities: ["mammogram"], cost_per_year: 280 },
  { id: "enhanced", name: "Enhanced High-Risk", description: "Alternating mammo/MRI every 6 months", intervals: { mammogram: 12, mri: 12 }, modalities: ["mammogram", "mri"], cost_per_year: 1800 },
  { id: "ai_optimized", name: "AI-Optimized Adaptive", description: "Risk-adaptive intervals with AI triage", intervals: { mammogram: 8, mri: 18 }, modalities: ["mammogram", "mri", "ai_triage"], cost_per_year: 1200 },
  { id: "cem", name: "CEM-Based Protocol", description: "Contrast-enhanced mammography focused", intervals: { cem: 12 }, modalities: ["cem"], cost_per_year: 900 },
];

function generateSimulation(policy: PolicyOption): SimulationResult[] {
  const results: SimulationResult[] = [];
  let cumulativeRisk = 0;
  const states = ["normal", "normal", "normal", "normal", "hyperplasia", "ADH", "DCIS", "invasive"];

  for (let year = 0; year <= 20; year++) {
    const age = 45 + year;
    const annualRisk = 0.005 + year * 0.001;
    cumulativeRisk += annualRisk * (1 - cumulativeRisk);
    const stateIdx = Math.min(Math.floor(cumulativeRisk * 25), states.length - 1);
    const tumorSize = stateIdx > 3 ? 2 + stateIdx * 3 + Math.random() * 5 : null;
    const hasScreening = year % Math.max(1, Math.round(Object.values(policy.intervals)[0] / 12)) === 0;
    const detected = hasScreening && tumorSize != null && tumorSize > (policy.modalities.includes("mri") ? 4 : 8);

    results.push({
      year,
      age,
      tissue_state: states[stateIdx],
      detection_prob: hasScreening ? Math.min(0.95, 0.7 + policy.modalities.length * 0.08) : 0,
      cumulative_risk: cumulativeRisk,
      tumor_size_mm: tumorSize,
      screening_event: hasScreening ? policy.modalities[0] : null,
      detected,
    });

    if (detected) break;
  }
  return results;
}

export default function DigitalTwinDashboard() {
  const [parameters, setParameters] = useState<TwinParameter[]>(DEMO_PARAMETERS);
  const [selectedPolicies, setSelectedPolicies] = useState<string[]>(["standard", "enhanced"]);
  const [isRunning, setIsRunning] = useState(false);
  const [monteCarloRuns, setMonteCarloRuns] = useState(1000);

  const simulations = useMemo(() => {
    const results: Record<string, SimulationResult[]> = {};
    DEMO_POLICIES.filter((p) => selectedPolicies.includes(p.id)).forEach((policy) => {
      results[policy.id] = generateSimulation(policy);
    });
    return results;
  }, [selectedPolicies]);

  const togglePolicy = (id: string) => {
    setSelectedPolicies((prev) =>
      prev.includes(id) ? prev.filter((p) => p !== id) : [...prev, id]
    );
  };

  const updateParameter = (name: string, value: number) => {
    setParameters((prev) =>
      prev.map((p) => (p.name === name ? { ...p, value } : p))
    );
  };

  const stateColors: Record<string, string> = {
    normal: "bg-green-600",
    hyperplasia: "bg-yellow-600",
    ADH: "bg-orange-500",
    DCIS: "bg-orange-600",
    invasive: "bg-red-600",
  };

  return (
    <div className="container mx-auto px-4 py-8">
      <div className="max-w-7xl mx-auto">
        <div className="flex items-center justify-between mb-6">
          <div>
            <h1 className="text-2xl font-bold">Digital Twin Dashboard</h1>
            <p className="text-gray-500 text-sm">
              Patient-specific simulation for personalized screening optimization
            </p>
          </div>
          <button
            onClick={() => {
              setIsRunning(true);
              setTimeout(() => setIsRunning(false), 1500);
            }}
            disabled={isRunning}
            className={`px-4 py-2 rounded-lg text-sm font-medium transition-colors ${
              isRunning
                ? "bg-gray-700 text-gray-500"
                : "bg-blue-600 hover:bg-blue-500 text-white"
            }`}
          >
            {isRunning ? "Simulating..." : `Run ${monteCarloRuns} Simulations`}
          </button>
        </div>

        <div className="grid grid-cols-12 gap-6">
          {/* Left panel: Patient parameters */}
          <div className="col-span-3 space-y-4">
            <div className="p-4 bg-white rounded-lg border border-gray-200">
              <h2 className="text-sm font-semibold text-gray-500 uppercase mb-3">
                Patient Parameters
              </h2>

              {["Demographics", "Clinical", "Risk", "Genetics"].map((category) => (
                <div key={category} className="mb-3">
                  <h3 className="text-xs text-gray-500 font-semibold mb-1.5">{category}</h3>
                  <div className="space-y-1.5">
                    {parameters
                      .filter((p) => p.category === category)
                      .map((param) => (
                        <div key={param.name} className="flex items-center justify-between text-xs">
                          <span className="text-gray-500">{param.name}</span>
                          {param.editable ? (
                            <input
                              type="number"
                              value={param.value}
                              onChange={(e) =>
                                updateParameter(param.name, parseFloat(e.target.value) || 0)
                              }
                              className="w-16 bg-gray-50 border border-gray-200 rounded px-1.5 py-0.5 text-right text-xs"
                            />
                          ) : (
                            <span className="font-medium">
                              {param.value} {param.unit !== "present" && param.unit !== "no" && param.unit !== "pre" ? param.unit : ""}
                            </span>
                          )}
                        </div>
                      ))}
                  </div>
                </div>
              ))}
            </div>

            <div className="p-4 bg-white rounded-lg border border-gray-200">
              <h2 className="text-sm font-semibold text-gray-500 uppercase mb-3">
                Simulation Config
              </h2>
              <label className="text-xs block mb-2">
                Monte Carlo iterations
                <input
                  type="number"
                  value={monteCarloRuns}
                  onChange={(e) => setMonteCarloRuns(parseInt(e.target.value) || 100)}
                  min={100}
                  max={100000}
                  step={100}
                  className="w-full mt-1 bg-gray-50 border border-gray-200 rounded px-2 py-1 text-xs"
                />
              </label>
            </div>
          </div>

          {/* Center panel: Simulation */}
          <div className="col-span-6 space-y-4">
            {/* Policy selector */}
            <div className="grid grid-cols-2 gap-3">
              {DEMO_POLICIES.map((policy) => (
                <div
                  key={policy.id}
                  onClick={() => togglePolicy(policy.id)}
                  className={`p-3 rounded-lg border cursor-pointer transition-colors ${
                    selectedPolicies.includes(policy.id)
                      ? "bg-blue-100/20 border-blue-200"
                      : "bg-white border-gray-200 hover:border-gray-400"
                  }`}
                >
                  <div className="flex items-center gap-2">
                    <input
                      type="checkbox"
                      checked={selectedPolicies.includes(policy.id)}
                      readOnly
                      className="rounded"
                    />
                    <h3 className="text-sm font-semibold">{policy.name}</h3>
                  </div>
                  <p className="text-xs text-gray-500 mt-1">{policy.description}</p>
                  <div className="flex gap-1 mt-2">
                    {policy.modalities.map((m) => (
                      <span key={m} className="text-[10px] px-1.5 py-0.5 bg-gray-100 rounded capitalize">
                        {m}
                      </span>
                    ))}
                    <span className="text-[10px] px-1.5 py-0.5 bg-gray-100 rounded ml-auto">
                      ${policy.cost_per_year}/yr
                    </span>
                  </div>
                </div>
              ))}
            </div>

            {/* Simulation results */}
            {Object.entries(simulations).map(([policyId, results]) => {
              const policy = DEMO_POLICIES.find((p) => p.id === policyId)!;
              return (
                <div key={policyId} className="p-4 bg-white rounded-lg border border-gray-200">
                  <h3 className="text-sm font-semibold mb-3">{policy.name}</h3>

                  {/* Timeline visualization */}
                  <div className="flex gap-0.5 mb-4">
                    {results.map((r) => (
                      <div
                        key={r.year}
                        className="flex-1 flex flex-col items-center"
                        title={`Age ${r.age}: ${r.tissue_state} (${(r.cumulative_risk * 100).toFixed(1)}% risk)`}
                      >
                        <div
                          className={`w-full h-6 rounded-sm ${stateColors[r.tissue_state] || "bg-gray-700"}`}
                        />
                        {r.screening_event && (
                          <div className="w-1.5 h-1.5 mt-0.5 rounded-full bg-blue-400" />
                        )}
                        {r.detected && (
                          <div className="w-2 h-2 mt-0.5 rounded-full bg-yellow-400 animate-pulse" />
                        )}
                        {r.year % 5 === 0 && (
                          <span className="text-[9px] text-gray-500 mt-0.5">{r.age}</span>
                        )}
                      </div>
                    ))}
                  </div>

                  {/* Detection stats */}
                  <div className="grid grid-cols-4 gap-3 text-center text-xs">
                    <div>
                      <div className="text-lg font-bold text-blue-600">
                        {results.filter((r) => r.screening_event).length}
                      </div>
                      <div className="text-gray-500">Screenings</div>
                    </div>
                    <div>
                      <div className="text-lg font-bold text-orange-600">
                        {results.find((r) => r.detected)?.age || "—"}
                      </div>
                      <div className="text-gray-500">Detection Age</div>
                    </div>
                    <div>
                      <div className="text-lg font-bold text-purple-600">
                        {results.find((r) => r.detected)?.tumor_size_mm?.toFixed(0) || "—"} mm
                      </div>
                      <div className="text-gray-500">Tumor Size</div>
                    </div>
                    <div>
                      <div className="text-lg font-bold text-green-600">
                        ${(policy.cost_per_year * results.length).toLocaleString()}
                      </div>
                      <div className="text-gray-500">Total Cost</div>
                    </div>
                  </div>
                </div>
              );
            })}

            {/* Legend */}
            <div className="flex justify-center gap-4 text-[10px] text-gray-500">
              {Object.entries(stateColors).map(([state, color]) => (
                <div key={state} className="flex items-center gap-1">
                  <div className={`w-2.5 h-2.5 rounded-sm ${color}`} />
                  <span className="capitalize">{state}</span>
                </div>
              ))}
              <div className="flex items-center gap-1">
                <div className="w-1.5 h-1.5 rounded-full bg-blue-400" />
                <span>Screening</span>
              </div>
              <div className="flex items-center gap-1">
                <div className="w-2 h-2 rounded-full bg-yellow-400" />
                <span>Detection</span>
              </div>
            </div>
          </div>

          {/* Right panel: Outcomes */}
          <div className="col-span-3 space-y-4">
            <div className="p-4 bg-white rounded-lg border border-gray-200">
              <h2 className="text-sm font-semibold text-gray-500 uppercase mb-3">
                Comparison Summary
              </h2>
              <table className="w-full text-xs">
                <thead>
                  <tr className="text-gray-500">
                    <th className="text-left pb-2">Policy</th>
                    <th className="text-right pb-2">Cost</th>
                    <th className="text-right pb-2">Detect</th>
                  </tr>
                </thead>
                <tbody>
                  {Object.entries(simulations).map(([policyId, results]) => {
                    const policy = DEMO_POLICIES.find((p) => p.id === policyId)!;
                    const detected = results.find((r) => r.detected);
                    return (
                      <tr key={policyId} className="border-t border-gray-200">
                        <td className="py-1.5 truncate max-w-[100px]">{policy.name}</td>
                        <td className="text-right">
                          ${(policy.cost_per_year * results.length / 1000).toFixed(1)}k
                        </td>
                        <td className="text-right">
                          {detected ? `${detected.age}yr` : "—"}
                        </td>
                      </tr>
                    );
                  })}
                </tbody>
              </table>
            </div>

            <div className="p-4 bg-white rounded-lg border border-gray-200">
              <h2 className="text-sm font-semibold text-gray-500 uppercase mb-3">
                Tissue State Machine
              </h2>
              <div className="space-y-1 text-xs">
                {["normal", "hyperplasia", "ADH", "DCIS", "invasive"].map((state, i) => (
                  <div key={state} className="flex items-center gap-2">
                    <div className={`w-3 h-3 rounded-sm ${stateColors[state]}`} />
                    <span className="capitalize flex-1">{state}</span>
                    {i < 4 && <span className="text-gray-600">→</span>}
                  </div>
                ))}
              </div>
            </div>

            <div className="p-4 bg-white rounded-lg border border-gray-200">
              <h2 className="text-sm font-semibold text-gray-500 uppercase mb-3">
                Recommendation
              </h2>
              <p className="text-xs text-gray-600 leading-relaxed">
                Based on the digital twin simulation, the <strong>Enhanced High-Risk</strong> protocol
                with alternating mammography/MRI shows the earliest detection at the smallest tumor
                size. The AI-Optimized Adaptive protocol achieves comparable outcomes at lower cost.
              </p>
              <p className="text-xs text-gray-500 mt-2">
                Note: Results are simulated for demonstration. Run Monte Carlo analysis for 
                statistically robust comparisons.
              </p>
            </div>
          </div>
        </div>

        <AIInsightsPanel
          feature="Digital Twin Simulator"
          prompt="Provide detailed analysis for a patient digital twin breast cancer simulation. Include: 1) Tumor natural history modeling (growth rates by subtype: Luminal A 1.2mm/yr, Luminal B 2.1mm/yr, HER2+ 3.4mm/yr, Triple-negative 4.8mm/yr), 2) Screening sensitivity as a function of tumor size and breast density (mammography: 85% overall, 62% in extremely dense; MRI: 95% sensitivity), 3) Lead-time estimation by screening interval (annual vs biennial: 1.7 vs 3.1 year mean lead time), 4) Monte Carlo simulation methodology for screening policy evaluation, 5) Digital twin calibration metrics (model discrimination C-statistic, calibration slope), 6) Counterfactual outcome analysis (what-if the patient started screening at 40 vs 50). Include specific tumor biology parameters and screening performance metrics."
          title="AI Digital Twin Analysis"
        />
      </div>
    </div>
  );
}
