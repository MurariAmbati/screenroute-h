// made by murari ambati
"use client";

import React, { useState } from "react";
import { AIInsightsPanel } from "@/components/ai-insights-panel";

interface GeneticVariant {
  gene: string;
  variant: string;
  significance: string;
  riskMultiplier: number;
  population: string;
  confidence: number;
}

const MOCK_GENETIC_DATA: GeneticVariant[] = [
  { gene: "BRCA1", variant: "c.68_69delAG", significance: "Pathogenic", riskMultiplier: 5.2, population: "Ashkenazi Jewish", confidence: 0.99 },
  { gene: "BRCA2", variant: "c.5946delT", significance: "Likely Pathogenic", riskMultiplier: 3.8, population: "General", confidence: 0.95 },
  { gene: "ATM", variant: "c.7271T>G", significance: "VUS", riskMultiplier: 1.5, population: "European", confidence: 0.65 },
  { gene: "CHEK2", variant: "c.1100delC", significance: "Pathogenic", riskMultiplier: 2.3, population: "Northern European", confidence: 0.98 },
  { gene: "PALB2", variant: "c.3113G>A", significance: "Likely Pathogenic", riskMultiplier: 3.2, population: "General", confidence: 0.92 },
  { gene: "TP53", variant: "—", significance: "Negative", riskMultiplier: 1.0, population: "N/A", confidence: 1.0 },
];

const POLYGENIC_SCORE = {
  score: 1.42,
  percentile: 87,
  snpsAnalyzed: 313,
  riskCategory: "Above Average",
};

export default function GeneticRiskPage() {
  const [activeTab, setActiveTab] = useState<"panel" | "polygenic" | "recommendations">("panel");

  const significanceColor = (sig: string) => {
    switch (sig) {
      case "Pathogenic": return "bg-red-100 text-red-700";
      case "Likely Pathogenic": return "bg-orange-100 text-orange-700";
      case "VUS": return "bg-yellow-100 text-yellow-700";
      case "Negative": return "bg-green-100 text-green-700";
      default: return "bg-gray-100 text-gray-600";
    }
  };

  return (
    <div className="container mx-auto px-4 py-8">
      <div className="max-w-5xl mx-auto">
        <h1 className="text-2xl font-bold mb-2">Genetic Risk Assessment</h1>
        <p className="text-gray-500 mb-6">Comprehensive genetic testing results and polygenic risk score analysis</p>

        {/* Tabs */}
        <div className="flex gap-2 mb-6">
          {[
            { key: "panel" as const, label: "Gene Panel Results" },
            { key: "polygenic" as const, label: "Polygenic Risk Score" },
            { key: "recommendations" as const, label: "Screening Impact" },
          ].map((tab) => (
            <button
              key={tab.key}
              onClick={() => setActiveTab(tab.key)}
              className={`px-4 py-2 rounded-lg text-sm font-medium ${
                activeTab === tab.key ? "bg-blue-600 text-white" : "bg-white border"
              }`}
            >
              {tab.label}
            </button>
          ))}
        </div>

        {activeTab === "panel" && (
          <div className="bg-white rounded-xl shadow overflow-hidden">
            <table className="w-full">
              <thead>
                <tr className="bg-gray-50">
                  <th className="text-left px-4 py-3 text-sm font-medium">Gene</th>
                  <th className="text-left px-4 py-3 text-sm font-medium">Variant</th>
                  <th className="text-left px-4 py-3 text-sm font-medium">Significance</th>
                  <th className="text-right px-4 py-3 text-sm font-medium">Risk Multiplier</th>
                  <th className="text-left px-4 py-3 text-sm font-medium">Population</th>
                  <th className="text-right px-4 py-3 text-sm font-medium">Confidence</th>
                </tr>
              </thead>
              <tbody>
                {MOCK_GENETIC_DATA.map((v) => (
                  <tr key={v.gene} className="border-t">
                    <td className="px-4 py-3 font-mono font-bold">{v.gene}</td>
                    <td className="px-4 py-3 font-mono text-sm">{v.variant}</td>
                    <td className="px-4 py-3">
                      <span className={`text-xs px-2 py-0.5 rounded ${significanceColor(v.significance)}`}>{v.significance}</span>
                    </td>
                    <td className="px-4 py-3 text-right font-semibold">
                      {v.riskMultiplier > 1 ? (
                        <span className="text-red-600">{v.riskMultiplier}x</span>
                      ) : (
                        <span className="text-green-600">1.0x</span>
                      )}
                    </td>
                    <td className="px-4 py-3 text-sm text-gray-500">{v.population}</td>
                    <td className="px-4 py-3 text-right">{(v.confidence * 100).toFixed(0)}%</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}

        {activeTab === "polygenic" && (
          <div className="grid grid-cols-2 gap-6">
            <div className="bg-white rounded-xl shadow p-6">
              <h3 className="text-lg font-semibold mb-4">Polygenic Risk Score (PRS)</h3>
              <div className="space-y-4">
                <div className="text-center p-6 bg-gray-50 rounded-lg">
                  <div className="text-4xl font-bold text-blue-600">{POLYGENIC_SCORE.score}</div>
                  <div className="text-sm text-gray-500 mt-1">Standardized PRS</div>
                </div>
                <div className="grid grid-cols-2 gap-4">
                  <div className="p-3 bg-gray-50 rounded">
                    <div className="text-sm text-gray-500">Percentile</div>
                    <div className="text-xl font-bold">{POLYGENIC_SCORE.percentile}th</div>
                  </div>
                  <div className="p-3 bg-gray-50 rounded">
                    <div className="text-sm text-gray-500">SNPs Analyzed</div>
                    <div className="text-xl font-bold">{POLYGENIC_SCORE.snpsAnalyzed}</div>
                  </div>
                </div>
                <div className="p-3 rounded-lg bg-orange-50 border border-orange-200">
                  <span className="text-sm font-medium text-orange-800">
                    Category: {POLYGENIC_SCORE.riskCategory}
                  </span>
                </div>
              </div>
            </div>
            <div className="bg-white rounded-xl shadow p-6">
              <h3 className="text-lg font-semibold mb-4">PRS Distribution</h3>
              <div className="relative h-48 bg-gray-50 rounded-lg p-4">
                <div className="absolute bottom-4 left-4 right-4 h-32 flex items-end">
                  {Array.from({ length: 20 }).map((_, i) => {
                    const height = Math.exp(-0.5 * Math.pow((i - 10) / 3, 2)) * 100;
                    const isHighlight = i === Math.floor(POLYGENIC_SCORE.percentile / 5);
                    return (
                      <div key={i} className="flex-1 px-0.5">
                        <div
                          className={`rounded-t ${isHighlight ? "bg-red-500" : "bg-blue-300"}`}
                          style={{ height: `${height}%` }}
                        />
                      </div>
                    );
                  })}
                </div>
                <div className="absolute bottom-0 left-4 right-4 flex justify-between text-xs text-gray-400">
                  <span>Low Risk</span>
                  <span>Average</span>
                  <span>High Risk</span>
                </div>
              </div>
              <p className="text-xs text-gray-500 mt-2">
                Red bar indicates patient position. Score above 87% of the reference population.
              </p>
            </div>
          </div>
        )}

        {activeTab === "recommendations" && (
          <div className="space-y-4">
            <div className="bg-white rounded-xl shadow p-6">
              <h3 className="text-lg font-semibold mb-4">Genetic Risk Impact on Screening</h3>
              <div className="space-y-4">
                <div className="p-4 bg-red-50 border border-red-200 rounded-lg">
                  <h4 className="font-semibold text-red-800">BRCA1/2 Pathogenic Variant Detected</h4>
                  <ul className="mt-2 text-sm text-red-700 space-y-1 list-disc list-inside">
                    <li>Annual mammography starting age 30</li>
                    <li>Annual breast MRI starting age 25</li>
                    <li>Consider risk-reducing surgery discussion</li>
                    <li>Referral to genetic counselor recommended</li>
                    <li>Family cascade testing recommended</li>
                  </ul>
                </div>
                <div className="p-4 bg-orange-50 border border-orange-200 rounded-lg">
                  <h4 className="font-semibold text-orange-800">CHEK2/PALB2 Moderate Penetrance</h4>
                  <ul className="mt-2 text-sm text-orange-700 space-y-1 list-disc list-inside">
                    <li>Annual mammography starting age 30-35</li>
                    <li>Consider supplemental MRI</li>
                    <li>Enhanced surveillance protocol</li>
                  </ul>
                </div>
                <div className="p-4 bg-yellow-50 border border-yellow-200 rounded-lg">
                  <h4 className="font-semibold text-yellow-800">High Polygenic Risk Score</h4>
                  <ul className="mt-2 text-sm text-yellow-700 space-y-1 list-disc list-inside">
                    <li>Consider earlier screening initiation</li>
                    <li>Annual rather than biennial screening interval</li>
                    <li>Combined risk assessment with clinical factors</li>
                  </ul>
                </div>
                <div className="p-4 bg-blue-50 border border-blue-200 rounded-lg">
                  <h4 className="font-semibold text-blue-800">Combined Genetic Risk Modifier</h4>
                  <p className="text-sm text-blue-700 mt-1">
                    Overall risk modifier: <span className="font-bold">3.8x</span> baseline population risk.
                    Lifetime risk estimate: <span className="font-bold">62%</span> (vs 12.5% population average).
                  </p>
                </div>
              </div>
            </div>
          </div>
        )}

        <div className="mt-6">
          <AIInsightsPanel
            feature="Genetic Risk Assessment"
            prompt="Provide comprehensive genetic risk analysis for breast cancer. Cover all major susceptibility genes: BRCA1 (39-87% lifetime risk), BRCA2 (22-84%), PALB2 (33-58%), ATM (25-52%), CHEK2 (25-37%), TP53 (Li-Fraumeni), CDH1, STK11, PTEN. Explain polygenic risk scores (PRS), how SNP panels work (313-SNP, genome-wide), and how to combine monogenic + polygenic risk. Include NCCN genetic testing criteria, recommended screening protocols for each mutation (MRI frequency, risk-reducing surgery options), and pharmacogenomic implications (PARP inhibitors, platinum sensitivity)."
            title="AI Genetic Risk Analysis"
          />
        </div>
      </div>
    </div>
  );
}
