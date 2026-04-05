// made by murari ambati
"use client";

import { useState } from "react";
import { RiskFactorForm } from "@/components/risk/risk-factor-form";
import { RiskResults } from "@/components/risk/risk-results";
import { usePatientStore } from "@/stores/patient-store";
import { AIInsightsPanel } from "@/components/ai-insights-panel";

export default function MyRiskPage() {
  const { riskAssessment } = usePatientStore();
  const [showResults, setShowResults] = useState(false);

  return (
    <div className="container mx-auto px-4 py-8">
      <div className="mb-8">
        <h1 className="text-3xl font-bold">My Risk Assessment</h1>
        <p className="mt-2 text-muted-foreground">
          Enter your demographics, family history, and clinical factors to
          compute personalized breast cancer risk estimates.
        </p>
      </div>

      <div className="grid gap-8 lg:grid-cols-2">
        <div>
          <RiskFactorForm onSubmit={() => setShowResults(true)} />
        </div>

        {showResults && riskAssessment && (
          <div>
            <RiskResults assessment={riskAssessment} />
          </div>
        )}
      </div>

      <div className="mt-8">
        <AIInsightsPanel
          feature="Personal Risk Assessment"
          prompt="Provide a comprehensive overview of breast cancer risk assessment models and their clinical application. Cover: Tyrer-Cuzick (IBIS), Gail, BRCAPRO, and BOADICEA models — how each works, which risk factors they incorporate, their validated accuracy (AUC), and when to use each. Explain lifetime risk thresholds (>20% for MRI screening), 5-year risk significance, and how breast density, family history, genetic mutations (BRCA1/2, PALB2, ATM, CHEK2), and reproductive factors affect risk. Include current NCCN high-risk screening guidelines."
          title="AI Risk Assessment Insights"
        />
      </div>
    </div>
  );
}
