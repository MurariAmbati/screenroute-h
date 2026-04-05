// made by murari ambati
"use client";

import { useState, useCallback } from "react";
import { Check, AlertTriangle, XCircle, Dna } from "lucide-react";
import { AIInsightsPanel } from "@/components/ai-insights-panel";

interface Trial {
  nct_id: string;
  title: string;
  phase: string;
  status: string;
  match_score: number;
  sponsor: string;
  conditions: string[];
  interventions: string[];
  met_criteria: string[];
  unmet_criteria: string[];
  exclusions: string[];
  recommendation: string;
}

interface ChemopreventionResult {
  drug: string;
  metabolizer_status: string;
  recommendation: string;
  warnings: string[];
  alternatives: string[];
  evidence_level: string;
}

const DEMO_TRIALS: Trial[] = [
  {
    nct_id: "NCT_SCREEN_001",
    title: "AI-Enhanced MRI Screening for High-Risk Women",
    phase: "Phase 3",
    status: "Recruiting",
    match_score: 0.95,
    sponsor: "Academic Medical Center",
    conditions: ["Breast Cancer Screening", "High Risk"],
    interventions: ["Abbreviated Breast MRI", "AI-assisted reading"],
    met_criteria: ["Age >= 30", "Lifetime risk >= 20%", "Female sex"],
    unmet_criteria: [],
    exclusions: [],
    recommendation: "Highly eligible — consider referral",
  },
  {
    nct_id: "NCT_PREV_002",
    title: "Low-Dose Tamoxifen for Intermediate Risk Women",
    phase: "Phase 3",
    status: "Recruiting",
    match_score: 0.75,
    sponsor: "National Cancer Institute",
    conditions: ["Breast Cancer Prevention"],
    interventions: ["Tamoxifen 5mg", "Placebo"],
    met_criteria: ["Age >= 35", "5-year risk >= 1.7%"],
    unmet_criteria: ["Menopausal status unknown"],
    exclusions: [],
    recommendation: "Potentially eligible — verify missing criteria",
  },
  {
    nct_id: "NCT_DENSE_004",
    title: "Contrast-Enhanced Mammography for Dense Breasts",
    phase: "Phase 3",
    status: "Recruiting",
    match_score: 0.85,
    sponsor: "Academic Medical Center",
    conditions: ["Dense Breasts", "Supplemental Screening"],
    interventions: ["Contrast-Enhanced Mammography", "Digital Breast Tomosynthesis"],
    met_criteria: ["Age 40-74", "Heterogeneously or extremely dense"],
    unmet_criteria: [],
    exclusions: [],
    recommendation: "Highly eligible — consider referral",
  },
];

const DEMO_CHEMOPREVENTION: ChemopreventionResult[] = [
  {
    drug: "tamoxifen",
    metabolizer_status: "intermediate",
    recommendation: "CAUTION with tamoxifen — CYP2D6 intermediate metabolizer. Consider dose increase to 40mg or alternative agent.",
    warnings: ["Monitor endoxifen levels if available"],
    alternatives: ["exemestane", "anastrozole"],
    evidence_level: "1A",
  },
  {
    drug: "exemestane",
    metabolizer_status: "normal",
    recommendation: "Exemestane is an option for postmenopausal women.",
    warnings: [],
    alternatives: [],
    evidence_level: "1A",
  },
];

function ScoreBadge({ score }: { score: number }) {
  const color =
    score >= 0.8 ? "bg-green-600" : score >= 0.5 ? "bg-yellow-600" : "bg-red-600";
  return (
    <span className={`${color} text-white text-xs px-2 py-0.5 rounded-full font-medium`}>
      {(score * 100).toFixed(0)}% match
    </span>
  );
}

export default function ClinicalTrialsPage() {
  const [trials] = useState<Trial[]>(DEMO_TRIALS);
  const [chemoprevention] = useState<ChemopreventionResult[]>(DEMO_CHEMOPREVENTION);
  const [selectedTrial, setSelectedTrial] = useState<Trial | null>(null);
  const [activeTab, setActiveTab] = useState<"trials" | "chemoprevention" | "pharmacogenomics">("trials");

  return (
    <div className="container mx-auto px-4 py-8">
      <div className="max-w-5xl mx-auto">
        <h1 className="text-2xl font-bold mb-1">Clinical Trials & Pharmacogenomics</h1>
        <p className="text-gray-500 text-sm mb-6">
          AI-matched clinical trials and pharmacogenomics-guided chemoprevention
        </p>

        {/* Tabs */}
        <div className="flex gap-1 mb-6">
          {(["trials", "chemoprevention", "pharmacogenomics"] as const).map((tab) => (
            <button
              key={tab}
              onClick={() => setActiveTab(tab)}
              className={`px-4 py-2 text-sm rounded-lg transition-colors ${
                activeTab === tab
                  ? "bg-blue-600 text-white"
                  : "bg-gray-100 text-gray-500 hover:bg-gray-200"
              }`}
            >
              {tab.charAt(0).toUpperCase() + tab.slice(1).replace("_", " ")}
            </button>
          ))}
        </div>

        {/* Trials Tab */}
        {activeTab === "trials" && (
          <div className="space-y-4">
            <div className="flex items-center justify-between">
              <h2 className="text-lg font-semibold">Matched Clinical Trials</h2>
              <span className="text-sm text-gray-500">
                {trials.length} trials matched
              </span>
            </div>

            {trials.map((trial) => (
              <div
                key={trial.nct_id}
                onClick={() => setSelectedTrial(selectedTrial?.nct_id === trial.nct_id ? null : trial)}
                className="p-4 bg-white rounded-lg border border-gray-200 cursor-pointer hover:border-gray-300 transition-colors"
              >
                <div className="flex items-start justify-between mb-2">
                  <div>
                    <div className="flex items-center gap-2 mb-1">
                      <ScoreBadge score={trial.match_score} />
                      <span className="text-xs text-gray-500">{trial.nct_id}</span>
                      <span className="text-xs px-1.5 py-0.5 bg-gray-700 rounded">{trial.phase}</span>
                      <span className="text-xs px-1.5 py-0.5 bg-green-100 text-green-600 rounded">
                        {trial.status}
                      </span>
                    </div>
                    <h3 className="font-semibold text-sm">{trial.title}</h3>
                    <p className="text-xs text-gray-500 mt-0.5">{trial.sponsor}</p>
                  </div>
                </div>

                <div className="flex gap-1.5 mt-2">
                  {trial.interventions.map((int_) => (
                    <span key={int_} className="text-[10px] px-2 py-0.5 bg-blue-100/30 border border-blue-200 rounded-full">
                      {int_}
                    </span>
                  ))}
                </div>

                {selectedTrial?.nct_id === trial.nct_id && (
                  <div className="mt-4 pt-4 border-t border-gray-200 space-y-3">
                    <div>
                      <h4 className="text-xs font-semibold text-green-600 mb-1 flex items-center gap-1"><Check className="h-3 w-3" /> Met Criteria</h4>
                      <div className="flex flex-wrap gap-1">
                        {trial.met_criteria.map((c) => (
                          <span key={c} className="text-[10px] px-2 py-0.5 bg-green-100/30 border border-green-200 rounded">
                            {c}
                          </span>
                        ))}
                      </div>
                    </div>

                    {trial.unmet_criteria.length > 0 && (
                      <div>
                        <h4 className="text-xs font-semibold text-yellow-600 mb-1 flex items-center gap-1"><AlertTriangle className="h-3 w-3" /> Unverified Criteria</h4>
                        <div className="flex flex-wrap gap-1">
                          {trial.unmet_criteria.map((c) => (
                            <span key={c} className="text-[10px] px-2 py-0.5 bg-yellow-100/30 border border-yellow-800 rounded">
                              {c}
                            </span>
                          ))}
                        </div>
                      </div>
                    )}

                    {trial.exclusions.length > 0 && (
                      <div>
                        <h4 className="text-xs font-semibold text-red-600 mb-1 flex items-center gap-1"><XCircle className="h-3 w-3" /> Exclusions Triggered</h4>
                        <div className="flex flex-wrap gap-1">
                          {trial.exclusions.map((c) => (
                            <span key={c} className="text-[10px] px-2 py-0.5 bg-red-100/30 border border-red-200 rounded">
                              {c}
                            </span>
                          ))}
                        </div>
                      </div>
                    )}

                    <div className="p-2 bg-gray-100 rounded text-xs">
                      <span className="font-semibold">Recommendation: </span>
                      {trial.recommendation}
                    </div>
                  </div>
                )}
              </div>
            ))}
          </div>
        )}

        {/* Chemoprevention Tab */}
        {activeTab === "chemoprevention" && (
          <div className="space-y-4">
            <h2 className="text-lg font-semibold">Chemoprevention Evaluation</h2>
            <p className="text-sm text-gray-500">
              Pharmacogenomics-guided assessment of chemoprevention agents
            </p>

            {chemoprevention.map((result) => (
              <div
                key={result.drug}
                className="p-4 bg-white rounded-lg border border-gray-200"
              >
                <div className="flex items-center gap-3 mb-2">
                  <h3 className="font-semibold capitalize">{result.drug}</h3>
                  <span className="text-xs px-2 py-0.5 bg-purple-100 text-purple-300 rounded-full">
                    {result.metabolizer_status} metabolizer
                  </span>
                  <span className="text-xs px-2 py-0.5 bg-gray-700 rounded">
                    Evidence: {result.evidence_level}
                  </span>
                </div>

                <p className="text-sm text-gray-600 mb-3">{result.recommendation}</p>

                {result.warnings.length > 0 && (
                  <div className="mb-2">
                    {result.warnings.map((w) => (
                      <div key={w} className="flex items-center gap-1.5 text-xs text-yellow-600">
                        <AlertTriangle className="h-3 w-3" /> {w}
                      </div>
                    ))}
                  </div>
                )}

                {result.alternatives.length > 0 && (
                  <div className="flex items-center gap-2 text-xs text-gray-500">
                    <span>Alternatives:</span>
                    {result.alternatives.map((alt) => (
                      <span key={alt} className="px-2 py-0.5 bg-gray-100 rounded capitalize">
                        {alt}
                      </span>
                    ))}
                  </div>
                )}
              </div>
            ))}
          </div>
        )}

        {/* Pharmacogenomics Tab */}
        {activeTab === "pharmacogenomics" && (
          <div className="space-y-4">
            <h2 className="text-lg font-semibold">Pharmacogenomic Profile</h2>

            <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
              <div className="p-4 bg-white rounded-lg border border-gray-200">
                <h3 className="text-sm font-semibold text-pink-400 mb-3 flex items-center gap-1"><Dna className="h-4 w-4" /> CYP2D6</h3>
                <div className="space-y-2 text-sm">
                  <div className="flex justify-between">
                    <span className="text-gray-500">Diplotype</span>
                    <span className="font-mono">*1/*41</span>
                  </div>
                  <div className="flex justify-between">
                    <span className="text-gray-500">Activity Score</span>
                    <span>1.5</span>
                  </div>
                  <div className="flex justify-between">
                    <span className="text-gray-500">Phenotype</span>
                    <span className="text-yellow-600">Intermediate Metabolizer</span>
                  </div>
                  <div className="flex justify-between">
                    <span className="text-gray-500">Predicted Endoxifen</span>
                    <span>~30 nM</span>
                  </div>
                  <div className="flex justify-between">
                    <span className="text-gray-500">Therapeutic Threshold</span>
                    <span className="flex items-center gap-1">5.97 nM <Check className="h-3 w-3" /></span>
                  </div>
                </div>
              </div>

              <div className="p-4 bg-white rounded-lg border border-gray-200">
                <h3 className="text-sm font-semibold text-pink-400 mb-3 flex items-center gap-1"><Dna className="h-4 w-4" /> CYP3A4</h3>
                <div className="space-y-2 text-sm">
                  <div className="flex justify-between">
                    <span className="text-gray-500">Diplotype</span>
                    <span className="font-mono">*1/*1</span>
                  </div>
                  <div className="flex justify-between">
                    <span className="text-gray-500">Phenotype</span>
                    <span className="text-green-600">Normal Metabolizer</span>
                  </div>
                  <div className="flex justify-between">
                    <span className="text-gray-500">Impact</span>
                    <span>Standard dosing appropriate</span>
                  </div>
                </div>
              </div>

              <div className="p-4 bg-white rounded-lg border border-gray-200">
                <h3 className="text-sm font-semibold text-pink-400 mb-3 flex items-center gap-1"><Dna className="h-4 w-4" /> UGT1A8</h3>
                <div className="space-y-2 text-sm">
                  <div className="flex justify-between">
                    <span className="text-gray-500">Diplotype</span>
                    <span className="font-mono">*1/*1</span>
                  </div>
                  <div className="flex justify-between">
                    <span className="text-gray-500">Phenotype</span>
                    <span className="text-green-600">Normal</span>
                  </div>
                  <div className="flex justify-between">
                    <span className="text-gray-500">Relevance</span>
                    <span>Raloxifene metabolism</span>
                  </div>
                </div>
              </div>

              <div className="p-4 bg-white rounded-lg border border-gray-200">
                <h3 className="text-sm font-semibold text-pink-400 mb-3 flex items-center gap-1"><Dna className="h-4 w-4" /> CHEK2</h3>
                <div className="space-y-2 text-sm">
                  <div className="flex justify-between">
                    <span className="text-gray-500">Variant</span>
                    <span className="font-mono text-red-600">c.1100delC</span>
                  </div>
                  <div className="flex justify-between">
                    <span className="text-gray-500">Classification</span>
                    <span className="text-red-600">Pathogenic</span>
                  </div>
                  <div className="flex justify-between">
                    <span className="text-gray-500">Risk Impact</span>
                    <span>2-3x lifetime risk</span>
                  </div>
                  <div className="flex justify-between">
                    <span className="text-gray-500">Screening Impact</span>
                    <span>Consider annual MRI</span>
                  </div>
                </div>
              </div>
            </div>
          </div>
        )}

        <AIInsightsPanel
          feature="Clinical Trial Matcher"
          prompt="Analyze breast cancer screening clinical trial matching for a patient. Include: 1) Overview of active NCI and industry-sponsored breast cancer screening trials (TMIST, WISDOM, MyPeBS, DENSE trial results), 2) Eligibility criteria patterns for screening trials (age, risk level, BRCA status, density), 3) Chemoprevention options (tamoxifen, raloxifene, aromatase inhibitors) with NNT and risk reduction data, 4) Novel screening modalities in trials (abbreviated MRI, contrast-enhanced spectral mammography, liquid biopsy/ctDNA), 5) Trial matching algorithm methodology, 6) Patient-specific enrollment recommendations based on risk factors. Include specific reduction percentages and NCI trial IDs."
          title="AI Trial Matching Insights"
        />
      </div>
    </div>
  );
}
