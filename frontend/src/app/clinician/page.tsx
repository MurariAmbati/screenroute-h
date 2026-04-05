// made by murari ambati
"use client";

import { Tabs, TabsContent, TabsList, TabsTrigger } from "@radix-ui/react-tabs";
import { AIInsightsPanel } from "@/components/ai-insights-panel";
import { DicomViewerPanel } from "@/components/clinician/dicom-viewer-panel";
import { CausalDagPanel } from "@/components/clinician/causal-dag-panel";
import { PatientSummaryPanel } from "@/components/clinician/patient-summary-panel";
import { CdsHooksPanel } from "@/components/clinician/cds-hooks-panel";
import { AiReasoningPanel } from "@/components/clinician/ai-reasoning-panel";
import { ScreeningHistoryTimeline } from "@/components/clinician/screening-history-timeline";

export default function ClinicianDashboardPage() {
  return (
    <div className="container mx-auto px-4 py-8">
      <div className="mb-8">
        <h1 className="text-3xl font-bold">Clinical Dashboard</h1>
        <p className="mt-2 text-muted-foreground">
          Full clinical view with DICOM imaging, AI overlay, causal reasoning,
          and CDS integration for shared decision-making.
        </p>
      </div>

      <div className="grid gap-6 lg:grid-cols-3">
        {/* Left: Patient summary */}
        <div className="space-y-6">
          <PatientSummaryPanel />
          <ScreeningHistoryTimeline />
        </div>

        {/* Center: Main clinical view */}
        <div className="lg:col-span-2">
          <Tabs defaultValue="imaging" className="w-full">
            <TabsList className="mb-4 flex gap-1 rounded-lg bg-muted p-1">
              <TabsTrigger
                value="imaging"
                className="flex-1 rounded-md px-3 py-2 text-sm font-medium data-[state=active]:bg-background data-[state=active]:shadow-sm"
              >
                DICOM Viewer
              </TabsTrigger>
              <TabsTrigger
                value="causal"
                className="flex-1 rounded-md px-3 py-2 text-sm font-medium data-[state=active]:bg-background data-[state=active]:shadow-sm"
              >
                Causal DAG
              </TabsTrigger>
              <TabsTrigger
                value="reasoning"
                className="flex-1 rounded-md px-3 py-2 text-sm font-medium data-[state=active]:bg-background data-[state=active]:shadow-sm"
              >
                AI Reasoning
              </TabsTrigger>
              <TabsTrigger
                value="cds"
                className="flex-1 rounded-md px-3 py-2 text-sm font-medium data-[state=active]:bg-background data-[state=active]:shadow-sm"
              >
                CDS Hooks
              </TabsTrigger>
            </TabsList>

            <TabsContent value="imaging" className="rounded-xl border p-4">
              <DicomViewerPanel />
            </TabsContent>
            <TabsContent value="causal" className="rounded-xl border p-4">
              <CausalDagPanel />
            </TabsContent>
            <TabsContent value="reasoning" className="rounded-xl border p-4">
              <AiReasoningPanel />
            </TabsContent>
            <TabsContent value="cds" className="rounded-xl border p-4">
              <CdsHooksPanel />
            </TabsContent>
          </Tabs>
        </div>

        <AIInsightsPanel
          feature="Clinician Dashboard"
          prompt="Generate a comprehensive clinical decision support summary for a breast cancer screening clinician dashboard. Include: 1) DICOM imaging interpretation guidelines (BI-RADS lexicon, assessment categories 0-6 with management recommendations), 2) Causal DAG interpretation for screening decisions (direct/indirect effects of risk factors), 3) CDS Hooks integration points (patient-view, order-select, order-sign) with FHIR-based triggers, 4) AI reasoning transparency requirements (FDA guidance on clinical AI, explainability standards), 5) Clinical workflow optimization (screening recall rates, biopsy concordance, cancer detection per 1000 screens), 6) Multi-disciplinary team collaboration patterns. Provide actionable insights for the radiologist/oncologist."
          title="AI Clinical Decision Support"
        />
      </div>
    </div>
  );
}
