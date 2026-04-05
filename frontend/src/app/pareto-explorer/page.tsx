// made by murari ambati
"use client";

import { useState, useMemo } from "react";
import { Star } from "lucide-react";
import { AIInsightsPanel } from "@/components/ai-insights-panel";

interface PolicyPoint {
  id: string;
  objectives: {
    detection_rate: number;
    early_stage_rate: number;
    overdiagnosis_rate: number;
    cost_per_qaly: number;
    radiation_dose: number;
    false_positive_rate: number;
    equity_gap: number;
    life_years_gained: number;
  };
  policy: {
    mammogram_interval: number;
    mri_interval: number | null;
    start_age: number;
    stop_age: number;
    risk_modifier: number;
    modalities: string[];
  };
  is_pareto: boolean;
  rank: number;
  crowding_distance: number;
}

const generateParetoFront = (): PolicyPoint[] => {
  const points: PolicyPoint[] = [];
  for (let i = 0; i < 80; i++) {
    const detection = 0.55 + Math.random() * 0.4;
    const cost = 200 + Math.random() * 3000;
    const overdiag = Math.random() * 0.15;
    const fp = 0.02 + Math.random() * 0.12;
    const radiation = 1 + Math.random() * 8;
    const equity = Math.random() * 0.3;
    const earlyStage = detection * (0.6 + Math.random() * 0.3);
    const lifeYears = detection * (0.5 + Math.random() * 2);

    const isParetoCandidate =
      detection > 0.8 && cost < 1500 && overdiag < 0.05 && fp < 0.08;

    points.push({
      id: `policy-${i}`,
      objectives: {
        detection_rate: detection,
        early_stage_rate: earlyStage,
        overdiagnosis_rate: overdiag,
        cost_per_qaly: cost,
        radiation_dose: radiation,
        false_positive_rate: fp,
        equity_gap: equity,
        life_years_gained: lifeYears,
      },
      policy: {
        mammogram_interval: Math.floor(6 + Math.random() * 30),
        mri_interval: Math.random() > 0.5 ? Math.floor(12 + Math.random() * 24) : null,
        start_age: Math.floor(35 + Math.random() * 15),
        stop_age: Math.floor(70 + Math.random() * 10),
        risk_modifier: 0.5 + Math.random() * 1.5,
        modalities: Math.random() > 0.5 ? ["mammogram", "mri"] : ["mammogram"],
      },
      is_pareto: isParetoCandidate || i < 10,
      rank: isParetoCandidate || i < 10 ? 1 : Math.floor(2 + Math.random() * 5),
      crowding_distance: Math.random() * 5,
    });
  }
  return points;
};

type ObjectiveKey = keyof PolicyPoint["objectives"];

const OBJECTIVE_LABELS: Record<ObjectiveKey, { label: string; higher_better: boolean; format: (v: number) => string }> = {
  detection_rate: { label: "Detection Rate", higher_better: true, format: (v) => `${(v * 100).toFixed(1)}%` },
  early_stage_rate: { label: "Early Stage", higher_better: true, format: (v) => `${(v * 100).toFixed(1)}%` },
  overdiagnosis_rate: { label: "Overdiagnosis", higher_better: false, format: (v) => `${(v * 100).toFixed(1)}%` },
  cost_per_qaly: { label: "Cost/QALY", higher_better: false, format: (v) => `$${v.toFixed(0)}` },
  radiation_dose: { label: "Radiation (mSv)", higher_better: false, format: (v) => v.toFixed(1) },
  false_positive_rate: { label: "False Positive", higher_better: false, format: (v) => `${(v * 100).toFixed(1)}%` },
  equity_gap: { label: "Equity Gap", higher_better: false, format: (v) => v.toFixed(3) },
  life_years_gained: { label: "Life-Years Gained", higher_better: true, format: (v) => v.toFixed(2) },
};

export default function ParetoExplorer() {
  const [data] = useState<PolicyPoint[]>(() => generateParetoFront());
  const [xAxis, setXAxis] = useState<ObjectiveKey>("detection_rate");
  const [yAxis, setYAxis] = useState<ObjectiveKey>("cost_per_qaly");
  const [colorBy, setColorBy] = useState<ObjectiveKey>("overdiagnosis_rate");
  const [showParetoOnly, setShowParetoOnly] = useState(false);
  const [selectedPoint, setSelectedPoint] = useState<PolicyPoint | null>(null);
  const [hoveredPoint, setHoveredPoint] = useState<PolicyPoint | null>(null);

  const filteredData = useMemo(
    () => (showParetoOnly ? data.filter((d) => d.is_pareto) : data),
    [data, showParetoOnly]
  );

  const xRange = useMemo(() => {
    const vals = filteredData.map((d) => d.objectives[xAxis]);
    return { min: Math.min(...vals), max: Math.max(...vals) };
  }, [filteredData, xAxis]);

  const yRange = useMemo(() => {
    const vals = filteredData.map((d) => d.objectives[yAxis]);
    return { min: Math.min(...vals), max: Math.max(...vals) };
  }, [filteredData, yAxis]);

  const colorRange = useMemo(() => {
    const vals = filteredData.map((d) => d.objectives[colorBy]);
    return { min: Math.min(...vals), max: Math.max(...vals) };
  }, [filteredData, colorBy]);

  const getColor = (value: number): string => {
    const normalized = (value - colorRange.min) / (colorRange.max - colorRange.min || 1);
    const r = Math.round(59 + normalized * (239 - 59));
    const g = Math.round(130 - normalized * 80);
    const b = Math.round(246 - normalized * 178);
    return `rgb(${r}, ${g}, ${b})`;
  };

  const CHART_W = 600;
  const CHART_H = 400;
  const PADDING = 50;

  const scaleX = (v: number) =>
    PADDING + ((v - xRange.min) / (xRange.max - xRange.min || 1)) * (CHART_W - 2 * PADDING);
  const scaleY = (v: number) =>
    CHART_H - PADDING - ((v - yRange.min) / (yRange.max - yRange.min || 1)) * (CHART_H - 2 * PADDING);

  const paretoFront = useMemo(() => {
    const pareto = filteredData
      .filter((d) => d.is_pareto)
      .sort((a, b) => a.objectives[xAxis] - b.objectives[xAxis]);
    if (pareto.length < 2) return "";
    return pareto.map((p, i) => `${i === 0 ? "M" : "L"}${scaleX(p.objectives[xAxis])},${scaleY(p.objectives[yAxis])}`).join(" ");
  }, [filteredData, xAxis, yAxis, xRange, yRange]);

  const activePoint = hoveredPoint || selectedPoint;

  return (
    <div className="container mx-auto px-4 py-8">
      <div className="max-w-7xl mx-auto">
        <h1 className="text-2xl font-bold mb-1">Multi-Objective Policy Explorer</h1>
        <p className="text-gray-500 text-sm mb-6">
          Explore Pareto-optimal screening policies across competing objectives
        </p>

        <div className="grid grid-cols-12 gap-6">
          {/* Controls */}
          <div className="col-span-3 space-y-4">
            <div className="p-4 bg-white rounded-lg border border-gray-200">
              <h2 className="text-xs font-semibold text-gray-500 uppercase mb-3">Axes</h2>
              <label className="text-xs block mb-2">
                X Axis
                <select
                  value={xAxis}
                  onChange={(e) => setXAxis(e.target.value as ObjectiveKey)}
                  className="w-full mt-1 bg-gray-50 border border-gray-200 rounded px-2 py-1 text-xs"
                >
                  {Object.entries(OBJECTIVE_LABELS).map(([key, { label }]) => (
                    <option key={key} value={key}>{label}</option>
                  ))}
                </select>
              </label>
              <label className="text-xs block mb-2">
                Y Axis
                <select
                  value={yAxis}
                  onChange={(e) => setYAxis(e.target.value as ObjectiveKey)}
                  className="w-full mt-1 bg-gray-50 border border-gray-200 rounded px-2 py-1 text-xs"
                >
                  {Object.entries(OBJECTIVE_LABELS).map(([key, { label }]) => (
                    <option key={key} value={key}>{label}</option>
                  ))}
                </select>
              </label>
              <label className="text-xs block mb-2">
                Color By
                <select
                  value={colorBy}
                  onChange={(e) => setColorBy(e.target.value as ObjectiveKey)}
                  className="w-full mt-1 bg-gray-50 border border-gray-200 rounded px-2 py-1 text-xs"
                >
                  {Object.entries(OBJECTIVE_LABELS).map(([key, { label }]) => (
                    <option key={key} value={key}>{label}</option>
                  ))}
                </select>
              </label>
            </div>

            <div className="p-4 bg-white rounded-lg border border-gray-200">
              <h2 className="text-xs font-semibold text-gray-500 uppercase mb-3">Filters</h2>
              <label className="flex items-center gap-2 text-xs">
                <input
                  type="checkbox"
                  checked={showParetoOnly}
                  onChange={(e) => setShowParetoOnly(e.target.checked)}
                />
                Pareto-optimal only ({data.filter((d) => d.is_pareto).length} policies)
              </label>
              <div className="mt-3 text-xs text-gray-500">
                Total: {filteredData.length} policies
              </div>
            </div>

            {/* Selected policy detail */}
            {activePoint && (
              <div className="p-4 bg-blue-50 rounded-lg border border-blue-200">
                <h2 className="text-xs font-semibold text-blue-600 uppercase mb-3">
                  {activePoint.is_pareto ? <><Star className="h-3 w-3 inline fill-current" /> Pareto-Optimal</> : `Rank ${activePoint.rank}`}
                </h2>

                <div className="space-y-1.5 text-xs mb-3">
                  {(Object.entries(OBJECTIVE_LABELS) as [ObjectiveKey, typeof OBJECTIVE_LABELS[ObjectiveKey]][]).map(
                    ([key, { label, format }]) => (
                      <div key={key} className="flex justify-between">
                        <span className="text-gray-500">{label}</span>
                        <span className="font-medium">{format(activePoint.objectives[key])}</span>
                      </div>
                    )
                  )}
                </div>

                <h3 className="text-xs font-semibold text-gray-500 mb-1.5">Policy Config</h3>
                <div className="space-y-1 text-xs">
                  <div className="flex justify-between">
                    <span className="text-gray-500">Mammo Interval</span>
                    <span>{activePoint.policy.mammogram_interval}mo</span>
                  </div>
                  {activePoint.policy.mri_interval && (
                    <div className="flex justify-between">
                      <span className="text-gray-500">MRI Interval</span>
                      <span>{activePoint.policy.mri_interval}mo</span>
                    </div>
                  )}
                  <div className="flex justify-between">
                    <span className="text-gray-500">Ages</span>
                    <span>{activePoint.policy.start_age}–{activePoint.policy.stop_age}</span>
                  </div>
                  <div className="flex gap-1 mt-1">
                    {activePoint.policy.modalities.map((m) => (
                      <span key={m} className="px-1.5 py-0.5 bg-gray-100 rounded capitalize text-[10px]">
                        {m}
                      </span>
                    ))}
                  </div>
                </div>
              </div>
            )}
          </div>

          {/* Chart */}
          <div className="col-span-9">
            <div className="bg-white rounded-lg border border-gray-200 p-4">
              <svg
                viewBox={`0 0 ${CHART_W} ${CHART_H}`}
                className="w-full"
                style={{ maxHeight: "500px" }}
              >
                {/* Grid */}
                {Array.from({ length: 5 }, (_, i) => {
                  const y = PADDING + (i * (CHART_H - 2 * PADDING)) / 4;
                  const x = PADDING + (i * (CHART_W - 2 * PADDING)) / 4;
                  return (
                    <g key={i}>
                      <line x1={PADDING} y1={y} x2={CHART_W - PADDING} y2={y} stroke="#333" strokeWidth={0.5} />
                      <line x1={x} y1={PADDING} x2={x} y2={CHART_H - PADDING} stroke="#333" strokeWidth={0.5} />
                    </g>
                  );
                })}

                {/* Axes */}
                <line x1={PADDING} y1={CHART_H - PADDING} x2={CHART_W - PADDING} y2={CHART_H - PADDING} stroke="#666" />
                <line x1={PADDING} y1={PADDING} x2={PADDING} y2={CHART_H - PADDING} stroke="#666" />

                {/* Axis labels */}
                <text x={CHART_W / 2} y={CHART_H - 10} fill="#888" fontSize={11} textAnchor="middle">
                  {OBJECTIVE_LABELS[xAxis].label}
                </text>
                <text x={15} y={CHART_H / 2} fill="#888" fontSize={11} textAnchor="middle" transform={`rotate(-90, 15, ${CHART_H / 2})`}>
                  {OBJECTIVE_LABELS[yAxis].label}
                </text>

                {/* Pareto front line */}
                {paretoFront && (
                  <path d={paretoFront} fill="none" stroke="rgba(59, 130, 246, 0.5)" strokeWidth={2} strokeDasharray="5,3" />
                )}

                {/* Points */}
                {filteredData.map((point) => {
                  const cx = scaleX(point.objectives[xAxis]);
                  const cy = scaleY(point.objectives[yAxis]);
                  const isActive = activePoint?.id === point.id;

                  return (
                    <g key={point.id}>
                      <circle
                        cx={cx}
                        cy={cy}
                        r={isActive ? 7 : point.is_pareto ? 5 : 3.5}
                        fill={getColor(point.objectives[colorBy])}
                        stroke={isActive ? "#fff" : point.is_pareto ? "#3b82f6" : "none"}
                        strokeWidth={isActive ? 2 : 1}
                        opacity={point.is_pareto ? 1 : 0.6}
                        cursor="pointer"
                        onMouseEnter={() => setHoveredPoint(point)}
                        onMouseLeave={() => setHoveredPoint(null)}
                        onClick={() => setSelectedPoint(point)}
                      />
                      {point.is_pareto && (
                        <polygon
                          points={`${cx},${cy - 14} ${cx + 2.5},${cy - 9} ${cx + 7},${cy - 9} ${cx + 3.5},${cy - 5.5} ${cx + 5},${cy - 1} ${cx},${cy - 4} ${cx - 5},${cy - 1} ${cx - 3.5},${cy - 5.5} ${cx - 7},${cy - 9} ${cx - 2.5},${cy - 9}`}
                          fill="#3b82f6"
                        />
                      )}
                    </g>
                  );
                })}
              </svg>

              {/* Color legend */}
              <div className="flex items-center justify-center gap-2 mt-3 text-xs text-gray-500">
                <span>{OBJECTIVE_LABELS[colorBy].format(colorRange.min)}</span>
                <div className="w-32 h-2 rounded" style={{
                  background: `linear-gradient(to right, ${getColor(colorRange.min)}, ${getColor(colorRange.max)})`
                }} />
                <span>{OBJECTIVE_LABELS[colorBy].format(colorRange.max)}</span>
                <span className="ml-2 text-gray-500">({OBJECTIVE_LABELS[colorBy].label})</span>
              </div>
            </div>

            {/* Pareto table */}
            <div className="mt-4 bg-white rounded-lg border border-gray-200 p-4">
              <h3 className="text-sm font-semibold mb-3">
                Pareto-Optimal Policies ({data.filter((d) => d.is_pareto).length})
              </h3>
              <div className="overflow-x-auto">
                <table className="w-full text-xs">
                  <thead>
                    <tr className="text-gray-500 border-b border-gray-200">
                      <th className="text-left py-2 px-1">Policy</th>
                      {(Object.entries(OBJECTIVE_LABELS) as [ObjectiveKey, typeof OBJECTIVE_LABELS[ObjectiveKey]][]).map(
                        ([key, { label }]) => (
                          <th key={key} className="text-right py-2 px-1 whitespace-nowrap">
                            {label}
                          </th>
                        )
                      )}
                    </tr>
                  </thead>
                  <tbody>
                    {data
                      .filter((d) => d.is_pareto)
                      .sort((a, b) => b.objectives.detection_rate - a.objectives.detection_rate)
                      .slice(0, 10)
                      .map((point) => (
                        <tr
                          key={point.id}
                          onClick={() => setSelectedPoint(point)}
                          className="border-b border-gray-200 hover:bg-gray-50 cursor-pointer"
                        >
                          <td className="py-1.5 px-1 font-mono text-blue-600">
                            {point.id.slice(0, 10)}
                          </td>
                          {(Object.entries(OBJECTIVE_LABELS) as [ObjectiveKey, typeof OBJECTIVE_LABELS[ObjectiveKey]][]).map(
                            ([key, { format }]) => (
                              <td key={key} className="text-right py-1.5 px-1">
                                {format(point.objectives[key])}
                              </td>
                            )
                          )}
                        </tr>
                      ))}
                  </tbody>
                </table>
              </div>
            </div>
          </div>
        </div>

        <div className="mt-6">
          <AIInsightsPanel
            feature="Pareto Frontier Explorer"
            prompt="Explain Pareto-optimal screening policy analysis for breast cancer. Cover: what the Pareto frontier represents (trade-offs between competing objectives), how to interpret dominated vs non-dominated screening policies, key trade-off dimensions (sensitivity vs specificity, detection vs overdiagnosis, cost vs QALYs, equity vs efficiency), how CISNET microsimulation models generate the frontier, and practical guidance for selecting an optimal policy from the frontier based on institutional priorities and population characteristics."
            title="AI Pareto Analysis"
          />
        </div>
      </div>
    </div>
  );
}
