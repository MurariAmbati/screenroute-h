// made by murari ambati
"use client";

import { RouteFrontierChart } from "@/components/routes/route-frontier-chart";
import { RouteTimeline } from "@/components/routes/route-timeline";
import { RouteDetails } from "@/components/routes/route-details";
import { ValueOfInformationPanel } from "@/components/routes/value-of-information";
import { usePatientStore } from "@/stores/patient-store";
import { useSimulationStore } from "@/stores/simulation-store";
import { AIInsightsPanel } from "@/components/ai-insights-panel";

export default function MyRoutePage() {
  const { riskAssessment } = usePatientStore();
  const { simulationResult, isRunning } = useSimulationStore();

  if (!riskAssessment) {
    return (
      <div className="container mx-auto px-4 py-8">
        <div className="rounded-lg border p-12 text-center">
          <h2 className="mb-4 text-2xl font-semibold">
            Complete Risk Assessment First
          </h2>
          <p className="text-muted-foreground">
            Please complete your risk assessment on the &quot;My Risk&quot; tab
            to generate your personalized screening route.
          </p>
        </div>
      </div>
    );
  }

  return (
    <div className="container mx-auto px-4 py-8">
      <div className="mb-8">
        <h1 className="text-3xl font-bold">My Screening Route</h1>
        <p className="mt-2 text-muted-foreground">
          Your personalized screening schedule on the benefit-harm frontier.
          Each dot represents a screening policy — find your optimal trade-off.
        </p>
      </div>

      {/* The signature visualization */}
      <div className="mb-8 rounded-xl border p-6">
        <h2 className="mb-4 text-xl font-semibold">Benefit–Harm Frontier</h2>
        <RouteFrontierChart
          simulationResult={simulationResult}
          isRunning={isRunning}
        />
      </div>

      <div className="grid gap-8 lg:grid-cols-2">
        <RouteTimeline />
        <div className="space-y-6">
          <RouteDetails />
          <ValueOfInformationPanel />
        </div>
      </div>

      <div className="mt-8">
        <AIInsightsPanel
          feature="My Screening Route"
          prompt="Provide personalized breast cancer screening route guidance. Cover: how benefit-harm frontier analysis determines optimal screening schedules, interpretation of QALYs and life-years gained, value of information analysis (when additional testing adds clinical value), how to read screening timeline visualizations, understanding screening modality recommendations (digital mammography, tomosynthesis, MRI, ultrasound), and how risk reclassification over time adjusts the recommended route. Include NCCN and ACR personalized screening guidelines."
          title="AI Route Advisor"
        />
      </div>
    </div>
  );
}
