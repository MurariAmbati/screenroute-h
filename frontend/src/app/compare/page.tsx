// made by murari ambati
"use client";

import { GuidelineComparisonTable } from "@/components/compare/guideline-comparison-table";
import { ComparisonFrontier } from "@/components/compare/comparison-frontier";
import { OutcomeSummary } from "@/components/compare/outcome-summary";
import { AIInsightsPanel } from "@/components/ai-insights-panel";

export default function CompareRoutesPage() {
  return (
    <div className="container mx-auto px-4 py-8">
      <div className="mb-8">
        <h1 className="text-3xl font-bold">Compare Screening Routes</h1>
        <p className="mt-2 text-muted-foreground">
          Side-by-side comparison of your personalized ScreenRoute policy against
          USPSTF, ACS, ACR, NCCN, and EUSOBI guidelines.
        </p>
      </div>

      <div className="mb-8 rounded-xl border p-6">
        <h2 className="mb-4 text-xl font-semibold">
          Guideline Comparison on Benefit–Harm Frontier
        </h2>
        <ComparisonFrontier />
      </div>

      <div className="grid gap-8 lg:grid-cols-2">
        <GuidelineComparisonTable />
        <OutcomeSummary />
      </div>

      <div className="mt-8">
        <AIInsightsPanel
          feature="Guideline Comparison"
          prompt="Compare major breast cancer screening guidelines in detail. Include: 1) USPSTF 2024 (age 40-74 biennial, B recommendation), 2) ACS (annual 45-54, biennial 55+, optional 40-44), 3) ACR (annual from 40, risk assessment at 25), 4) NCCN (risk-stratified, annual from 40, enhanced for high-risk), 5) EUSOBI (mammography 40-75, MRI for high-risk). For each: a) Starting age and interval, b) Risk stratification approach, c) Supplemental screening recommendations, d) Benefit-harm balance (cancers found per 1000, false positives, overdiagnosis rate), e) Cost-effectiveness (ICER per QALY). Conclude with evidence gaps and how ScreenRoute's personalized approach fills them."
          title="AI Guideline Comparison Analysis"
        />
      </div>
    </div>
  );
}
