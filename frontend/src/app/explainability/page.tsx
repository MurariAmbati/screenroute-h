// made by murari ambati
"use client";

import React, { useState, useMemo } from "react";
import { ChevronDown, ChevronRight } from "lucide-react";
import { AIInsightsPanel } from "@/components/ai-insights-panel";

type ExplanationType = "shap" | "attention" | "counterfactual" | "proof_tree" | "causal";

interface ShapValue {
  feature: string;
  value: number;
  contribution: number;
}

interface AttentionRegion {
  x: number;
  y: number;
  width: number;
  height: number;
  weight: number;
  label: string;
}

interface ProofStep {
  rule: string;
  confidence: number;
  source: string;
  children: ProofStep[];
}

interface CounterfactualExplanation {
  original_prediction: number;
  counterfactual_prediction: number;
  changes: { feature: string; from: string; to: string }[];
  explanation: string;
}

interface CausalPath {
  from: string;
  to: string;
  effect: number;
  type: "direct" | "indirect";
}

// --- SHAP Waterfall Chart ---
function ShapWaterfallChart({ values }: { values: ShapValue[] }) {
  const sorted = useMemo(
    () => [...values].sort((a, b) => Math.abs(b.contribution) - Math.abs(a.contribution)),
    [values]
  );
  const maxAbs = Math.max(...sorted.map((v) => Math.abs(v.contribution)), 0.01);

  return (
    <div className="space-y-2">
      <h3 className="text-lg font-semibold text-gray-700">SHAP Feature Contributions</h3>
      <div className="space-y-1">
        {sorted.map((v, i) => {
          const pct = (Math.abs(v.contribution) / maxAbs) * 100;
          const isPositive = v.contribution > 0;
          return (
            <div key={i} className="flex items-center gap-2 text-sm">
              <span className="w-40 truncate text-right text-gray-500">{v.feature}</span>
              <div className="relative h-6 flex-1 rounded bg-slate-800">
                <div
                  className={`absolute top-0 h-6 rounded ${
                    isPositive ? "bg-rose-500/70 left-1/2" : "bg-sky-500/70 right-1/2"
                  }`}
                  style={{ width: `${pct / 2}%` }}
                />
              </div>
              <span
                className={`w-20 text-right font-mono text-xs ${
                  isPositive ? "text-rose-400" : "text-sky-400"
                }`}
              >
                {v.contribution > 0 ? "+" : ""}
                {v.contribution.toFixed(4)}
              </span>
            </div>
          );
        })}
      </div>
      <p className="text-xs text-gray-500">
        Red bars increase risk prediction; blue bars decrease it.
      </p>
    </div>
  );
}

// --- Attention Heatmap Overlay ---
function AttentionHeatmap({ regions }: { regions: AttentionRegion[] }) {
  const maxWeight = Math.max(...regions.map((r) => r.weight), 0.01);

  return (
    <div className="space-y-2">
      <h3 className="text-lg font-semibold text-gray-700">Attention Map</h3>
      <div className="relative aspect-square w-full max-w-md rounded-lg bg-white border border-gray-200">
        <div className="absolute inset-0 flex items-center justify-center text-slate-600 text-sm">
          Mammogram Image Placeholder
        </div>
        {regions.map((region, i) => {
          const opacity = region.weight / maxWeight;
          return (
            <div
              key={i}
              className="absolute border-2 border-amber-400 rounded"
              style={{
                left: `${region.x}%`,
                top: `${region.y}%`,
                width: `${region.width}%`,
                height: `${region.height}%`,
                backgroundColor: `rgba(245, 158, 11, ${opacity * 0.4})`,
              }}
            >
              <span className="absolute -top-5 left-0 text-xs text-amber-300 whitespace-nowrap">
                {region.label} ({(region.weight * 100).toFixed(0)}%)
              </span>
            </div>
          );
        })}
      </div>
      <p className="text-xs text-gray-500">
        Highlighted regions show where the model focused its attention.
      </p>
    </div>
  );
}

// --- Proof Tree Viewer (Neuro-Symbolic) ---
function ProofTreeViewer({ root }: { root: ProofStep }) {
  const [expanded, setExpanded] = useState<Set<string>>(new Set(["root"]));

  const toggle = (id: string) => {
    setExpanded((prev) => {
      const next = new Set(prev);
      if (next.has(id)) next.delete(id);
      else next.add(id);
      return next;
    });
  };

  const renderNode = (node: ProofStep, id: string, depth: number) => {
    const isOpen = expanded.has(id);
    const hasChildren = node.children.length > 0;
    const confColor =
      node.confidence > 0.8
        ? "text-emerald-400"
        : node.confidence > 0.5
        ? "text-amber-400"
        : "text-rose-400";

    return (
      <div key={id} className="ml-4" style={{ marginLeft: depth * 16 }}>
        <button
          onClick={() => toggle(id)}
          className="flex items-center gap-2 py-1 text-sm hover:bg-slate-800 rounded px-2 w-full text-left"
        >
          {hasChildren && (
            <span className="text-gray-500">{isOpen ? <ChevronDown className="h-3 w-3" /> : <ChevronRight className="h-3 w-3" />}</span>
          )}
          <span className="text-gray-700">{node.rule}</span>
          <span className={`font-mono text-xs ${confColor}`}>
            [{(node.confidence * 100).toFixed(0)}%]
          </span>
          <span className="text-xs text-gray-500 ml-auto">{node.source}</span>
        </button>
        {isOpen &&
          hasChildren &&
          node.children.map((child, i) =>
            renderNode(child, `${id}-${i}`, depth + 1)
          )}
      </div>
    );
  };

  return (
    <div className="space-y-2">
      <h3 className="text-lg font-semibold text-gray-700">
        Neuro-Symbolic Proof Tree
      </h3>
      <div className="rounded-lg border border-gray-200 bg-white p-3 max-h-96 overflow-y-auto">
        {renderNode(root, "root", 0)}
      </div>
      <p className="text-xs text-gray-500">
        Click nodes to expand the reasoning chain. Confidence shows the neural
        grounding probability.
      </p>
    </div>
  );
}

// --- Counterfactual Explanation Panel ---
function CounterfactualPanel({ explanation }: { explanation: CounterfactualExplanation }) {
  const delta = explanation.counterfactual_prediction - explanation.original_prediction;

  return (
    <div className="space-y-3">
      <h3 className="text-lg font-semibold text-gray-700">
        Counterfactual Explanation
      </h3>
      <div className="rounded-lg border border-gray-200 bg-white p-4">
        <p className="text-sm text-gray-600 mb-3">{explanation.explanation}</p>
        <div className="grid grid-cols-2 gap-4 mb-3">
          <div className="rounded bg-slate-800 p-3 text-center">
            <p className="text-xs text-gray-500">Original Prediction</p>
            <p className="text-2xl font-bold text-gray-700">
              {(explanation.original_prediction * 100).toFixed(1)}%
            </p>
          </div>
          <div className="rounded bg-slate-800 p-3 text-center">
            <p className="text-xs text-gray-500">Counterfactual</p>
            <p className="text-2xl font-bold text-gray-700">
              {(explanation.counterfactual_prediction * 100).toFixed(1)}%
            </p>
          </div>
        </div>
        <div
          className={`text-center text-sm font-medium ${
            delta > 0 ? "text-rose-400" : "text-emerald-400"
          }`}
        >
          {delta > 0 ? "↑" : "↓"} {Math.abs(delta * 100).toFixed(1)}% change
        </div>
        <div className="mt-3 space-y-1">
          <p className="text-xs font-medium text-gray-500">
            Changes required:
          </p>
          {explanation.changes.map((c, i) => (
            <div
              key={i}
              className="flex items-center gap-2 text-xs text-gray-600"
            >
              <span className="text-gray-500">{c.feature}:</span>
              <span className="text-rose-400 line-through">{c.from}</span>
              <span className="text-gray-500">→</span>
              <span className="text-emerald-400">{c.to}</span>
            </div>
          ))}
        </div>
      </div>
    </div>
  );
}

// --- Causal Pathway Viewer ---
function CausalPathwayViewer({ paths }: { paths: CausalPath[] }) {
  const maxEffect = Math.max(...paths.map((p) => Math.abs(p.effect)), 0.01);

  return (
    <div className="space-y-2">
      <h3 className="text-lg font-semibold text-gray-700">Causal Pathways</h3>
      <div className="rounded-lg border border-gray-200 bg-white p-4 space-y-2">
        {paths.map((path, i) => {
          const width = (Math.abs(path.effect) / maxEffect) * 100;
          const isPositive = path.effect > 0;
          return (
            <div key={i} className="flex items-center gap-3 text-sm">
              <span className="w-28 text-right text-gray-500 truncate">
                {path.from}
              </span>
              <span className="text-slate-600">→</span>
              <div className="flex-1 h-4 relative rounded bg-slate-800">
                <div
                  className={`h-4 rounded ${
                    isPositive ? "bg-rose-500/60" : "bg-emerald-500/60"
                  }`}
                  style={{ width: `${width}%` }}
                />
              </div>
              <span className="w-28 text-gray-500 truncate">{path.to}</span>
              <span
                className={`w-16 text-right text-xs font-mono ${
                  isPositive ? "text-rose-400" : "text-emerald-400"
                }`}
              >
                {path.effect > 0 ? "+" : ""}
                {path.effect.toFixed(3)}
              </span>
              <span
                className={`text-xs px-1.5 py-0.5 rounded ${
                  path.type === "direct"
                    ? "bg-violet-900 text-violet-300"
                    : "bg-slate-800 text-gray-500"
                }`}
              >
                {path.type}
              </span>
            </div>
          );
        })}
      </div>
    </div>
  );
}

// --- Mock Data ---
const MOCK_SHAP: ShapValue[] = [
  { feature: "Breast Density (BI-RADS D)", value: 4, contribution: 0.12 },
  { feature: "Age", value: 52, contribution: 0.08 },
  { feature: "Family History (1st degree)", value: 1, contribution: 0.15 },
  { feature: "Prior Biopsy", value: 1, contribution: 0.06 },
  { feature: "BMI", value: 28, contribution: -0.03 },
  { feature: "HRT Use", value: 0, contribution: -0.02 },
  { feature: "BRCA Status", value: 0, contribution: -0.05 },
  { feature: "Menarche Age", value: 12, contribution: 0.02 },
];

const MOCK_ATTENTION: AttentionRegion[] = [
  { x: 30, y: 25, width: 15, height: 12, weight: 0.85, label: "Calcification cluster" },
  { x: 55, y: 40, width: 20, height: 18, weight: 0.62, label: "Dense tissue region" },
  { x: 15, y: 60, width: 10, height: 10, weight: 0.35, label: "Architectural distortion" },
];

const MOCK_PROOF_TREE: ProofStep = {
  rule: "RECOMMEND: Annual MRI + Mammography",
  confidence: 0.92,
  source: "ScreenRoute Policy",
  children: [
    {
      rule: "HIGH_RISK(patient)",
      confidence: 0.88,
      source: "NCCN Guidelines",
      children: [
        { rule: "FAMILY_HISTORY_STRONG(patient)", confidence: 0.95, source: "Patient Record", children: [] },
        { rule: "LIFETIME_RISK > 20%", confidence: 0.85, source: "Tyrer-Cuzick Model", children: [] },
      ],
    },
    {
      rule: "MRI_INDICATED(patient)",
      confidence: 0.90,
      source: "ACR Guidelines",
      children: [
        { rule: "HIGH_RISK(patient)", confidence: 0.88, source: "Derived", children: [] },
        { rule: "DENSE_BREAST(patient, category_D)", confidence: 0.78, source: "BI-RADS Assessment", children: [] },
      ],
    },
  ],
};

const MOCK_COUNTERFACTUAL: CounterfactualExplanation = {
  original_prediction: 0.32,
  counterfactual_prediction: 0.12,
  changes: [
    { feature: "Screening Start Age", from: "50", to: "40" },
    { feature: "Screening Modality", from: "Mammography only", to: "MRI + Mammography" },
  ],
  explanation:
    "If screening had started at age 40 with MRI + mammography instead of mammography-only at 50, the predicted probability of late-stage diagnosis would decrease from 32% to 12%.",
};

const MOCK_CAUSAL: CausalPath[] = [
  { from: "Screening Modality", to: "Detection Rate", effect: 0.18, type: "direct" },
  { from: "Screening Modality", to: "Survival", effect: 0.12, type: "indirect" },
  { from: "Breast Density", to: "Detection Rate", effect: -0.15, type: "direct" },
  { from: "Age", to: "Cancer Risk", effect: 0.22, type: "direct" },
  { from: "Genetic Risk", to: "Cancer Risk", effect: 0.35, type: "direct" },
  { from: "Cancer Risk", to: "Survival", effect: -0.20, type: "indirect" },
];

// --- Main Page ---
export default function ExplainabilityPage() {
  const [activeTab, setActiveTab] = useState<ExplanationType>("shap");

  const tabs: { id: ExplanationType; label: string }[] = [
    { id: "shap", label: "SHAP Values" },
    { id: "attention", label: "Attention Map" },
    { id: "proof_tree", label: "Proof Tree" },
    { id: "counterfactual", label: "Counterfactual" },
    { id: "causal", label: "Causal Paths" },
  ];

  return (
    <div className="container mx-auto px-4 py-8">
      <div className="mx-auto max-w-6xl px-4 py-8">
        <header className="mb-8">
          <h1 className="text-3xl font-bold tracking-tight">
            Explainable AI Dashboard
          </h1>
          <p className="mt-2 text-gray-500">
            Understand why ScreenRoute made each screening recommendation through
            multiple explanation modalities.
          </p>
        </header>

        {/* Patient Summary Card */}
        <div className="mb-6 rounded-xl border border-gray-200 bg-gray-50 p-4">
          <div className="grid grid-cols-2 gap-4 sm:grid-cols-4">
            <div>
              <p className="text-xs text-gray-500">Patient</p>
              <p className="font-medium">Jane D. (ID: SCR-2024-0847)</p>
            </div>
            <div>
              <p className="text-xs text-gray-500">Risk Score</p>
              <p className="font-medium text-amber-400">32% (High)</p>
            </div>
            <div>
              <p className="text-xs text-gray-500">Recommendation</p>
              <p className="font-medium text-emerald-400">Annual MRI + Mammo</p>
            </div>
            <div>
              <p className="text-xs text-gray-500">Confidence</p>
              <p className="font-medium">92%</p>
            </div>
          </div>
        </div>

        {/* Tab Navigation */}
        <div className="mb-6 flex gap-1 rounded-lg bg-white p-1">
          {tabs.map((tab) => (
            <button
              key={tab.id}
              onClick={() => setActiveTab(tab.id)}
              className={`flex-1 rounded-md px-4 py-2 text-sm font-medium transition-colors ${
                activeTab === tab.id
                  ? "bg-indigo-600 text-white"
                  : "text-gray-500 hover:text-gray-700 hover:bg-slate-800"
              }`}
            >
              {tab.label}
            </button>
          ))}
        </div>

        {/* Tab Content */}
        <div className="rounded-xl border border-gray-200 bg-gray-50 p-6">
          {activeTab === "shap" && <ShapWaterfallChart values={MOCK_SHAP} />}
          {activeTab === "attention" && <AttentionHeatmap regions={MOCK_ATTENTION} />}
          {activeTab === "proof_tree" && <ProofTreeViewer root={MOCK_PROOF_TREE} />}
          {activeTab === "counterfactual" && (
            <CounterfactualPanel explanation={MOCK_COUNTERFACTUAL} />
          )}
          {activeTab === "causal" && <CausalPathwayViewer paths={MOCK_CAUSAL} />}
        </div>

        {/* Methodology Footer */}
        <div className="mt-6 rounded-lg border border-gray-200 bg-gray-50 p-4 text-xs text-gray-500">
          <p className="font-medium text-gray-500 mb-1">Explanation Methods</p>
          <ul className="list-disc list-inside space-y-0.5">
            <li>SHAP: TreeSHAP for tabular, GradientSHAP for imaging features</li>
            <li>Attention: Multi-head self-attention weights from foundation model adapter</li>
            <li>Proof Tree: Neuro-symbolic reasoning engine with differentiable forward chaining</li>
            <li>Counterfactual: SCM-based unit-level counterfactuals with normalizing flow mechanisms</li>
            <li>Causal Paths: do-calculus estimated via AIPW with sensitivity analysis</li>
          </ul>
        </div>

        <div className="mt-6">
          <AIInsightsPanel
            feature="AI Explainability"
            prompt="Explain AI explainability methods used in breast cancer screening decision support. Cover: SHAP values for tabular risk factors, GradientSHAP for mammogram image features, attention map visualization, counterfactual explanations (what-if changes to modify predictions), neuro-symbolic reasoning with proof trees, and causal inference with do-calculus. How do these methods build clinician trust? Discuss FDA requirements for AI/ML transparency in medical devices (SaMD), the role of model cards, and clinical validation requirements."
            title="AI Explainability Guide"
          />
        </div>
      </div>
    </div>
  );
}
