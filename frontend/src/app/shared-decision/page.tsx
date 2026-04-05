// made by murari ambati
"use client";

import React, { useState } from "react";
import { AIInsightsPanel } from "@/components/ai-insights-panel";

interface DecisionOption {
  id: string;
  name: string;
  modality: string;
  interval: string;
  benefitScore: number;
  harmScore: number;
  guideline: string;
  description: string;
}

const MOCK_OPTIONS: DecisionOption[] = [
  {
    id: "annual",
    name: "Annual Mammography",
    modality: "Mammography",
    interval: "12 months",
    benefitScore: 85,
    harmScore: 61,
    guideline: "ACR",
    description: "Yearly screening mammogram. Highest detection rate but more false positives.",
  },
  {
    id: "biennial",
    name: "Biennial Mammography",
    modality: "Mammography",
    interval: "24 months",
    benefitScore: 76,
    harmScore: 42,
    guideline: "USPSTF",
    description: "Mammogram every 2 years. Good balance of detection and harm reduction.",
  },
  {
    id: "personalized",
    name: "ScreenRoute Personalized",
    modality: "Mammography",
    interval: "18 months",
    benefitScore: 82,
    harmScore: 38,
    guideline: "ScreenRoute",
    description: "AI-optimized interval based on your individual risk factors.",
  },
  {
    id: "mri_plus",
    name: "Mammography + MRI",
    modality: "Mammography + MRI",
    interval: "12 months",
    benefitScore: 94,
    harmScore: 73,
    guideline: "NCCN",
    description: "Annual mammogram plus breast MRI. Recommended for high-risk patients.",
  },
];

const VALUE_DIMENSIONS = [
  { key: "detection", label: "Early Cancer Detection", description: "How important is catching cancer as early as possible?" },
  { key: "falsePositives", label: "Avoiding False Alarms", description: "How important is avoiding unnecessary callbacks and biopsies?" },
  { key: "overdiagnosis", label: "Minimizing Overdiagnosis", description: "Concern about finding cancers that would never cause harm?" },
  { key: "radiation", label: "Minimizing Radiation", description: "How concerned are you about cumulative radiation exposure?" },
  { key: "convenience", label: "Convenience", description: "How important is less frequent clinic visits?" },
  { key: "peace", label: "Peace of Mind", description: "How much does regular screening reduce your anxiety?" },
];

export default function SharedDecisionPage() {
  const [step, setStep] = useState(1);
  const [values, setValues] = useState<Record<string, number>>(
    Object.fromEntries(VALUE_DIMENSIONS.map((v) => [v.key, 50]))
  );
  const [selectedOption, setSelectedOption] = useState<string | null>(null);
  const [confidence, setConfidence] = useState(50);

  return (
    <div className="container mx-auto px-4 py-8">
      <div className="max-w-4xl mx-auto">
        <h1 className="text-2xl font-bold mb-2">Shared Decision-Making</h1>
        <p className="text-gray-500 mb-6">
          Work with your clinician to find the screening plan that best matches your values
        </p>

        {/* Steps */}
        <div className="flex gap-4 mb-8">
          {[
            { id: 1, label: "Your Values" },
            { id: 2, label: "Compare Options" },
            { id: 3, label: "Your Decision" },
          ].map((s) => (
            <button
              key={s.id}
              onClick={() => setStep(s.id)}
              className={`flex-1 py-3 rounded-lg text-center font-medium ${
                step === s.id ? "bg-blue-600 text-white" : "bg-white border"
              }`}
            >
              Step {s.id}: {s.label}
            </button>
          ))}
        </div>

        {/* Step 1: Values */}
        {step === 1 && (
          <div className="bg-white rounded-xl shadow p-6">
            <h3 className="text-lg font-semibold mb-4">What matters most to you?</h3>
            <p className="text-sm text-gray-500 mb-6">
              Move each slider to indicate how important each factor is in your screening decision.
            </p>
            <div className="space-y-6">
              {VALUE_DIMENSIONS.map((dim) => (
                <div key={dim.key}>
                  <div className="flex justify-between mb-1">
                    <span className="font-medium text-sm">{dim.label}</span>
                    <span className="text-sm text-gray-500">{values[dim.key]}%</span>
                  </div>
                  <p className="text-xs text-gray-400 mb-2">{dim.description}</p>
                  <input
                    type="range" min="0" max="100"
                    value={values[dim.key]}
                    onChange={(e) => setValues({ ...values, [dim.key]: Number(e.target.value) })}
                    className="w-full"
                  />
                  <div className="flex justify-between text-xs text-gray-400">
                    <span>Not important</span>
                    <span>Very important</span>
                  </div>
                </div>
              ))}
            </div>
            <button onClick={() => setStep(2)} className="mt-6 px-6 py-2 bg-blue-600 text-white rounded-lg">
              See My Options
            </button>
          </div>
        )}

        {/* Step 2: Compare */}
        {step === 2 && (
          <div className="space-y-4">
            <div className="bg-white rounded-xl shadow p-6">
              <h3 className="text-lg font-semibold mb-4">Your Personalized Options</h3>
              <p className="text-sm text-gray-500 mb-4">
                Based on your values, here are your screening options ranked by alignment with what matters to you.
              </p>
              <div className="space-y-4">
                {MOCK_OPTIONS.map((opt, idx) => (
                  <div
                    key={opt.id}
                    className={`p-4 rounded-lg border-2 cursor-pointer transition-all ${
                      selectedOption === opt.id
                        ? "border-blue-500 bg-blue-50"
                        : "border-gray-200 hover:border-blue-300"
                    }`}
                    onClick={() => setSelectedOption(opt.id)}
                  >
                    <div className="flex justify-between items-start">
                      <div>
                        <div className="flex items-center gap-2">
                          {idx === 0 && <span className="text-xs bg-green-100 text-green-700 px-2 py-0.5 rounded">Best Match</span>}
                          <span className="font-semibold">{opt.name}</span>
                        </div>
                        <p className="text-sm text-gray-500 mt-1">{opt.description}</p>
                      </div>
                      <span className="text-xs bg-gray-100 px-2 py-1 rounded">{opt.guideline}</span>
                    </div>
                    <div className="mt-3 grid grid-cols-3 gap-4 text-sm">
                      <div>
                        <span className="text-gray-500">Interval:</span>
                        <span className="ml-1 font-medium">{opt.interval}</span>
                      </div>
                      <div>
                        <span className="text-gray-500">Benefit:</span>
                        <span className="ml-1 font-medium text-green-600">{opt.benefitScore}%</span>
                      </div>
                      <div>
                        <span className="text-gray-500">Harm:</span>
                        <span className="ml-1 font-medium text-orange-600">{opt.harmScore}%</span>
                      </div>
                    </div>
                    <div className="mt-2">
                      <div className="flex gap-1">
                        <div className="h-2 rounded-l bg-green-400" style={{ width: `${opt.benefitScore}%` }} />
                        <div className="h-2 rounded-r bg-orange-400" style={{ width: `${opt.harmScore}%` }} />
                      </div>
                    </div>
                  </div>
                ))}
              </div>
              <button
                onClick={() => selectedOption && setStep(3)}
                disabled={!selectedOption}
                className="mt-6 px-6 py-2 bg-blue-600 text-white rounded-lg disabled:opacity-50"
              >
                Confirm Selection
              </button>
            </div>
          </div>
        )}

        {/* Step 3: Decision */}
        {step === 3 && (
          <div className="bg-white rounded-xl shadow p-6">
            <h3 className="text-lg font-semibold mb-4">Confirm Your Decision</h3>
            {selectedOption && (
              <div className="bg-green-50 border border-green-200 rounded-lg p-4 mb-6">
                <p className="font-medium text-green-800">
                  You selected: {MOCK_OPTIONS.find((o) => o.id === selectedOption)?.name}
                </p>
                <p className="text-sm text-green-600 mt-1">
                  {MOCK_OPTIONS.find((o) => o.id === selectedOption)?.description}
                </p>
              </div>
            )}
            <div className="mb-6">
              <label className="block text-sm font-medium mb-2">
                How confident are you in this decision? ({confidence}%)
              </label>
              <input
                type="range" min="0" max="100"
                value={confidence}
                onChange={(e) => setConfidence(Number(e.target.value))}
                className="w-full"
              />
              <div className="flex justify-between text-xs text-gray-400">
                <span>Not sure</span>
                <span>Very confident</span>
              </div>
            </div>
            <div className="mb-6">
              <label className="block text-sm font-medium mb-2">Additional Notes</label>
              <textarea
                className="w-full border rounded-lg px-3 py-2 h-24"
                placeholder="Any questions or concerns to discuss with your clinician..."
              />
            </div>
            <div className="flex gap-3">
              <button className="px-6 py-2 bg-green-600 text-white rounded-lg hover:bg-green-700">
                Submit Decision
              </button>
              <button className="px-6 py-2 border rounded-lg" onClick={() => setStep(2)}>
                Change Selection
              </button>
              <button className="px-6 py-2 border rounded-lg">
                Download Decision Aid (PDF)
              </button>
            </div>
          </div>
        )}

        <div className="mt-6">
          <AIInsightsPanel
            feature="Shared Decision Making"
            prompt="Explain the shared decision-making framework for breast cancer screening. Cover: how to present benefits vs harms of screening to patients, communicating absolute risk reduction, understanding patient values and preferences, decision aids evidence from Ottawa Decision Support Framework, screening option comparison (mammography frequency, supplemental imaging), and how to document informed consent. Include guidance from USPSTF, ACS, and ACR."
            title="AI Decision Support Guidance"
          />
        </div>
      </div>
    </div>
  );
}
