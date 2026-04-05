// made by murari ambati
"use client";

import React, { useState, ReactNode } from "react";
import { BarChart3, ClipboardList, Handshake, Scale, Target, RefreshCw, Hospital, Microscope } from "lucide-react";
import { AIInsightsPanel } from "@/components/ai-insights-panel";

interface ReportTemplate {
  id: string;
  name: string;
  description: string;
  icon: ReactNode;
  format: string;
}

const REPORT_TEMPLATES: ReportTemplate[] = [
  { id: "risk_summary", name: "Patient Risk Summary", description: "Individual risk assessment with confidence intervals", icon: <BarChart3 className="h-5 w-5" />, format: "PDF" },
  { id: "screening_rec", name: "Screening Recommendation", description: "Personalized screening plan with guideline comparison", icon: <ClipboardList className="h-5 w-5" />, format: "PDF" },
  { id: "decision_aid", name: "Shared Decision Aid", description: "Patient-clinician decision aid document", icon: <Handshake className="h-5 w-5" />, format: "PDF" },
  { id: "equity_report", name: "Equity Audit Report", description: "Population disparity analysis across demographics", icon: <Scale className="h-5 w-5" />, format: "HTML" },
  { id: "simulation_results", name: "Simulation Results", description: "Monte Carlo simulation output with Pareto frontiers", icon: <Target className="h-5 w-5" />, format: "HTML" },
  { id: "comparison", name: "Policy Comparison", description: "Multi-policy comparison with cost-effectiveness", icon: <RefreshCw className="h-5 w-5" />, format: "HTML" },
  { id: "fhir_diagnostic", name: "FHIR Diagnostic Report", description: "HL7 FHIR R4 DiagnosticReport resource", icon: <Hospital className="h-5 w-5" />, format: "JSON" },
  { id: "research_export", name: "Research Data Export", description: "De-identified dataset for research use", icon: <Microscope className="h-5 w-5" />, format: "CSV" },
];

export default function ReportsPage() {
  const [selectedTemplate, setSelectedTemplate] = useState<string | null>(null);
  const [generating, setGenerating] = useState(false);
  const [generatedReports, setGeneratedReports] = useState<Array<{
    id: string;
    name: string;
    format: string;
    generatedAt: string;
    size: string;
  }>>([
    { id: "1", name: "Risk Summary - Patient P-001", format: "PDF", generatedAt: "2024-01-15 14:30", size: "245 KB" },
    { id: "2", name: "Equity Audit Q4 2023", format: "HTML", generatedAt: "2024-01-10 09:15", size: "1.2 MB" },
    { id: "3", name: "Simulation Run #42 Results", format: "HTML", generatedAt: "2024-01-08 16:45", size: "3.8 MB" },
  ]);

  const handleGenerate = () => {
    if (!selectedTemplate) return;
    setGenerating(true);
    setTimeout(() => {
      const template = REPORT_TEMPLATES.find((t) => t.id === selectedTemplate);
      if (template) {
        setGeneratedReports((prev) => [
          {
            id: String(prev.length + 1),
            name: template.name,
            format: template.format,
            generatedAt: new Date().toLocaleString(),
            size: "-- KB",
          },
          ...prev,
        ]);
      }
      setGenerating(false);
      setSelectedTemplate(null);
    }, 1500);
  };

  return (
    <div className="container mx-auto px-4 py-8">
      <div className="max-w-6xl mx-auto">
        <h1 className="text-2xl font-bold mb-2">Reports</h1>
        <p className="text-gray-500 mb-6">Generate and download clinical, research, and compliance reports</p>

        {/* Report Templates */}
        <div className="mb-8">
          <h2 className="text-lg font-semibold mb-4">Generate New Report</h2>
          <div className="grid grid-cols-2 md:grid-cols-4 gap-4">
            {REPORT_TEMPLATES.map((t) => (
              <button
                key={t.id}
                onClick={() => setSelectedTemplate(t.id)}
                className={`p-4 rounded-xl border text-left transition-all ${
                  selectedTemplate === t.id
                    ? "border-blue-500 bg-blue-50 ring-2 ring-blue-200"
                    : "border-gray-200 bg-white hover:border-blue-300"
                }`}
              >
                <div className="text-2xl mb-2">{t.icon}</div>
                <div className="font-medium text-sm">{t.name}</div>
                <div className="text-xs text-gray-500 mt-1">{t.description}</div>
                <div className="mt-2">
                  <span className="text-xs px-2 py-0.5 rounded bg-gray-100">{t.format}</span>
                </div>
              </button>
            ))}
          </div>
          {selectedTemplate && (
            <div className="mt-4 flex gap-3">
              <button
                onClick={handleGenerate}
                disabled={generating}
                className="px-6 py-2 bg-blue-600 text-white rounded-lg hover:bg-blue-700 disabled:opacity-50"
              >
                {generating ? "Generating..." : "Generate Report"}
              </button>
              <button
                onClick={() => setSelectedTemplate(null)}
                className="px-6 py-2 border rounded-lg"
              >
                Cancel
              </button>
            </div>
          )}
        </div>

        {/* Generated Reports */}
        <div>
          <h2 className="text-lg font-semibold mb-4">Generated Reports</h2>
          <div className="bg-white rounded-xl shadow overflow-hidden">
            <table className="w-full">
              <thead>
                <tr className="bg-gray-50">
                  <th className="text-left px-4 py-3 text-sm font-medium">Report Name</th>
                  <th className="text-left px-4 py-3 text-sm font-medium">Format</th>
                  <th className="text-left px-4 py-3 text-sm font-medium">Generated</th>
                  <th className="text-left px-4 py-3 text-sm font-medium">Size</th>
                  <th className="text-right px-4 py-3 text-sm font-medium">Actions</th>
                </tr>
              </thead>
              <tbody>
                {generatedReports.map((r) => (
                  <tr key={r.id} className="border-t">
                    <td className="px-4 py-3 font-medium">{r.name}</td>
                    <td className="px-4 py-3">
                      <span className="text-xs px-2 py-0.5 rounded bg-gray-100">{r.format}</span>
                    </td>
                    <td className="px-4 py-3 text-sm text-gray-500">{r.generatedAt}</td>
                    <td className="px-4 py-3 text-sm text-gray-500">{r.size}</td>
                    <td className="px-4 py-3 text-right space-x-2">
                      <button className="text-sm text-blue-600 hover:underline">View</button>
                      <button className="text-sm text-blue-600 hover:underline">Download</button>
                      <button className="text-sm text-red-500 hover:underline">Delete</button>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>

        <div className="mt-6">
          <AIInsightsPanel
            feature="Clinical Reports"
            prompt="Guide clinical report generation for breast cancer screening programs. Cover: essential components of screening audit reports (sensitivity, specificity, CDR, recall rate, PPV), MQSA-required quality metrics and benchmarks, individual patient screening summaries, cohort-level outcome reports, how to interpret BI-RADS distribution trends, regulatory reporting requirements (FDA, state), and best practices for communicating screening results to referring physicians and patients."
            title="AI Report Guidance"
          />
        </div>
      </div>
    </div>
  );
}
