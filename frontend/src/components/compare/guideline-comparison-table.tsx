// made by murari ambati
"use client";

import { Check, X } from "lucide-react";

export function GuidelineComparisonTable() {
  const guidelines = [
    { name: "USPSTF", org: "US Preventive Services Task Force", startAge: 40, stopAge: 74, interval: "Biennial", modality: "Mammogram", supplemental: "None", riskBased: false },
    { name: "ACS", org: "American Cancer Society", startAge: 45, stopAge: 54, interval: "Annual 45-54, Biennial 55+", modality: "Mammogram", supplemental: "MRI for high-risk", riskBased: true },
    { name: "ACR", org: "American College of Radiology", startAge: 40, stopAge: 0, interval: "Annual", modality: "Mammogram", supplemental: "MRI for ≥20% lifetime risk", riskBased: true },
    { name: "NCCN", org: "National Comprehensive Cancer Network", startAge: 25, stopAge: 0, interval: "Risk-stratified", modality: "Mammogram", supplemental: "MRI for ≥20% lifetime risk", riskBased: true },
    { name: "ScreenRoute", org: "Personalized Policy", startAge: 0, stopAge: 0, interval: "Individualized", modality: "Optimized", supplemental: "Decision-theoretic", riskBased: true },
  ];

  return (
    <div className="rounded-xl border p-6">
      <h3 className="mb-4 text-lg font-semibold">Guideline Comparison</h3>
      <div className="overflow-x-auto">
        <table className="w-full text-sm">
          <thead>
            <tr className="border-b text-left">
              <th className="pb-2 font-medium">Guideline</th>
              <th className="pb-2 font-medium">Start</th>
              <th className="pb-2 font-medium">Interval</th>
              <th className="pb-2 font-medium">Supplemental</th>
              <th className="pb-2 font-medium">Risk-Based</th>
            </tr>
          </thead>
          <tbody>
            {guidelines.map((g) => (
              <tr
                key={g.name}
                className={`border-b last:border-0 ${
                  g.name === "ScreenRoute" ? "bg-primary/5 font-medium" : ""
                }`}
              >
                <td className="py-3">{g.name}</td>
                <td className="py-3">{g.startAge || "Varies"}</td>
                <td className="py-3">{g.interval}</td>
                <td className="py-3">{g.supplemental}</td>
                <td className="py-3">{g.riskBased ? <Check className="h-4 w-4 text-green-600 inline" /> : <X className="h-4 w-4 text-red-500 inline" />}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </div>
  );
}
