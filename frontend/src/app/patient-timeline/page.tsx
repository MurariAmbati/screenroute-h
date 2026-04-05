// made by murari ambati
"use client";

import { useState, useMemo, ReactNode } from "react";
import { Camera, Search, Microscope, ClipboardList, Pill, CalendarDays, BarChart3, Dna, ExternalLink } from "lucide-react";
import { AIInsightsPanel } from "@/components/ai-insights-panel";

interface TimelineEvent {
  id: string;
  date: string;
  type: "screening" | "diagnostic" | "biopsy" | "diagnosis" | "treatment" | "follow_up" | "risk_assessment" | "genetic_test" | "referral";
  title: string;
  description: string;
  provider?: string;
  result?: string;
  bi_rads?: number;
  risk_score?: number;
  modality?: string;
  status: "completed" | "scheduled" | "cancelled" | "pending";
}

interface PatientTimelineProps {
  patientId?: string;
}

const DEMO_EVENTS: TimelineEvent[] = [
  { id: "1", date: "2020-03-15", type: "risk_assessment", title: "Initial Risk Assessment", description: "Tyrer-Cuzick lifetime risk calculated", result: "Intermediate risk (18%)", risk_score: 0.18, status: "completed" },
  { id: "2", date: "2020-04-01", type: "screening", title: "Screening Mammogram", description: "Annual screening mammography", modality: "Mammogram", bi_rads: 1, result: "Negative", status: "completed" },
  { id: "3", date: "2021-04-10", type: "screening", title: "Screening Mammogram", description: "Annual screening mammography", modality: "Mammogram", bi_rads: 0, result: "Incomplete - Additional imaging needed", status: "completed" },
  { id: "4", date: "2021-04-20", type: "diagnostic", title: "Diagnostic Ultrasound", description: "Follow-up to BI-RADS 0 mammogram", modality: "Ultrasound", bi_rads: 3, result: "Probably benign finding", status: "completed" },
  { id: "5", date: "2021-05-01", type: "referral", title: "Genetic Counseling Referral", description: "Referred due to family history and intermediate risk", provider: "Dr. Johnson", status: "completed" },
  { id: "6", date: "2021-06-15", type: "genetic_test", title: "Genetic Panel Testing", description: "Multi-gene panel including BRCA1/2, PALB2, ATM, CHEK2", result: "CHEK2 variant detected (pathogenic)", status: "completed" },
  { id: "7", date: "2021-07-01", type: "risk_assessment", title: "Risk Reassessment", description: "Updated risk with genetic results", result: "High risk (28% lifetime)", risk_score: 0.28, status: "completed" },
  { id: "8", date: "2021-10-15", type: "screening", title: "6-Month Follow-up Mammogram", description: "BI-RADS 3 short interval follow-up", modality: "Mammogram", bi_rads: 3, result: "Probably benign - stable", status: "completed" },
  { id: "9", date: "2022-01-10", type: "screening", title: "Breast MRI", description: "Supplemental MRI screening for high-risk", modality: "MRI", bi_rads: 4, result: "Suspicious enhancement", status: "completed" },
  { id: "10", date: "2022-01-25", type: "biopsy", title: "MRI-Guided Biopsy", description: "Core needle biopsy of MRI-detected lesion", result: "ADH (Atypical Ductal Hyperplasia)", status: "completed" },
  { id: "11", date: "2022-02-15", type: "referral", title: "High-Risk Clinic Referral", description: "Referred for enhanced surveillance and chemoprevention discussion", provider: "Dr. Smith", status: "completed" },
  { id: "12", date: "2022-03-01", type: "treatment", title: "Chemoprevention Started", description: "Tamoxifen 20mg daily initiated after shared decision-making", status: "completed" },
  { id: "13", date: "2022-10-01", type: "screening", title: "Screening Mammogram", description: "Annual mammography", modality: "Mammogram", bi_rads: 2, result: "Benign finding", status: "completed" },
  { id: "14", date: "2023-04-01", type: "screening", title: "Breast MRI", description: "Annual supplemental MRI", modality: "MRI", bi_rads: 1, result: "Negative", status: "completed" },
  { id: "15", date: "2024-04-15", type: "screening", title: "Screening Mammogram", description: "Annual screening", modality: "Mammogram", status: "scheduled" },
  { id: "16", date: "2024-10-15", type: "screening", title: "Breast MRI", description: "Annual supplemental MRI", modality: "MRI", status: "scheduled" },
];

const typeConfig: Record<TimelineEvent["type"], { color: string; bgColor: string; icon: ReactNode }> = {
  screening: { color: "text-blue-600", bgColor: "bg-blue-50 border-blue-200", icon: <Camera className="h-4 w-4" /> },
  diagnostic: { color: "text-purple-600", bgColor: "bg-purple-50 border-purple-200", icon: <Search className="h-4 w-4" /> },
  biopsy: { color: "text-red-600", bgColor: "bg-red-50 border-red-200", icon: <Microscope className="h-4 w-4" /> },
  diagnosis: { color: "text-red-500", bgColor: "bg-red-50 border-red-600", icon: <ClipboardList className="h-4 w-4" /> },
  treatment: { color: "text-green-600", bgColor: "bg-green-50 border-green-200", icon: <Pill className="h-4 w-4" /> },
  follow_up: { color: "text-yellow-600", bgColor: "bg-yellow-50 border-yellow-200", icon: <CalendarDays className="h-4 w-4" /> },
  risk_assessment: { color: "text-orange-600", bgColor: "bg-orange-50 border-orange-200", icon: <BarChart3 className="h-4 w-4" /> },
  genetic_test: { color: "text-pink-600", bgColor: "bg-pink-50 border-pink-200", icon: <Dna className="h-4 w-4" /> },
  referral: { color: "text-cyan-600", bgColor: "bg-cyan-50 border-cyan-200", icon: <ExternalLink className="h-4 w-4" /> },
};

const biRadsColors: Record<number, string> = {
  0: "bg-gray-600", 1: "bg-green-600", 2: "bg-green-600",
  3: "bg-yellow-600", 4: "bg-orange-600", 5: "bg-red-600", 6: "bg-red-700",
};

export default function PatientTimeline() {
  const patientId = "demo-patient";
  const [events] = useState<TimelineEvent[]>(DEMO_EVENTS);
  const [selectedTypes, setSelectedTypes] = useState<Set<string>>(new Set(Object.keys(typeConfig)));
  const [selectedEvent, setSelectedEvent] = useState<TimelineEvent | null>(null);
  const [showRiskTrend, setShowRiskTrend] = useState(true);

  const filteredEvents = useMemo(
    () => events.filter((e) => selectedTypes.has(e.type)).sort((a, b) => a.date.localeCompare(b.date)),
    [events, selectedTypes]
  );

  const riskEvents = useMemo(
    () => events.filter((e) => e.risk_score !== undefined).sort((a, b) => a.date.localeCompare(b.date)),
    [events]
  );

  const toggleType = (type: string) => {
    setSelectedTypes((prev) => {
      const next = new Set(prev);
      if (next.has(type)) next.delete(type);
      else next.add(type);
      return next;
    });
  };

  return (
    <div className="container mx-auto px-4 py-8">
      <div className="max-w-4xl mx-auto">
        <div className="mb-6">
          <h1 className="text-2xl font-bold">Patient Journey Timeline</h1>
          <p className="text-gray-500 text-sm mt-1">
            Longitudinal view of screening history, diagnoses, and interventions
            {patientId && ` · Patient ${patientId}`}
          </p>
        </div>

        {/* Filters */}
        <div className="flex flex-wrap gap-2 mb-6">
          {Object.entries(typeConfig).map(([type, config]) => (
            <button
              key={type}
              onClick={() => toggleType(type)}
              className={`px-3 py-1 text-xs rounded-full border transition-all ${
                selectedTypes.has(type)
                  ? config.bgColor
                  : "bg-white border-gray-200 opacity-40"
              }`}
            >
              {config.icon} {type.replace("_", " ")}
            </button>
          ))}
          <label className="flex items-center gap-1.5 text-xs ml-4">
            <input
              type="checkbox"
              checked={showRiskTrend}
              onChange={(e) => setShowRiskTrend(e.target.checked)}
            />
            Risk trend
          </label>
        </div>

        {/* Risk trend chart */}
        {showRiskTrend && riskEvents.length > 0 && (
          <div className="mb-8 p-4 bg-white rounded-lg border border-gray-200">
            <h3 className="text-sm font-semibold text-gray-500 mb-3">Risk Score Trend</h3>
            <div className="flex items-end gap-4 h-20">
              {riskEvents.map((event) => (
                <div key={event.id} className="flex flex-col items-center gap-1">
                  <div
                    className="w-8 bg-orange-500 rounded-t"
                    style={{ height: `${(event.risk_score || 0) * 250}px` }}
                  />
                  <span className="text-[10px] text-gray-500">
                    {event.date.slice(0, 7)}
                  </span>
                  <span className="text-[10px] font-medium">
                    {((event.risk_score || 0) * 100).toFixed(0)}%
                  </span>
                </div>
              ))}
            </div>
          </div>
        )}

        {/* Timeline */}
        <div className="relative">
          {/* Vertical line */}
          <div className="absolute left-6 top-0 bottom-0 w-0.5 bg-gray-300" />

          <div className="space-y-4">
            {filteredEvents.map((event, idx) => {
              const config = typeConfig[event.type];
              const isSelected = selectedEvent?.id === event.id;

              return (
                <div key={event.id} className="relative flex gap-4">
                  {/* Dot on timeline */}
                  <div className="relative z-10 flex-shrink-0 w-12 flex justify-center">
                    <div
                      className={`w-3 h-3 rounded-full mt-5 ring-2 ring-gray-950 ${
                        event.status === "scheduled"
                          ? "bg-gray-600 ring-dashed"
                          : event.status === "cancelled"
                          ? "bg-gray-700"
                          : "bg-blue-500"
                      }`}
                    />
                  </div>

                  {/* Card */}
                  <div
                    onClick={() => setSelectedEvent(isSelected ? null : event)}
                    className={`flex-1 p-3 rounded-lg border cursor-pointer transition-all ${
                      isSelected
                        ? "ring-1 ring-blue-500 " + config.bgColor
                        : config.bgColor + " hover:ring-1 hover:ring-gray-600"
                    } ${event.status === "cancelled" ? "opacity-50 line-through" : ""}`}
                  >
                    <div className="flex items-start justify-between">
                      <div>
                        <div className="flex items-center gap-2">
                          <span>{config.icon}</span>
                          <h3 className={`text-sm font-semibold ${config.color}`}>
                            {event.title}
                          </h3>
                          {event.status === "scheduled" && (
                            <span className="text-[10px] px-1.5 py-0.5 bg-gray-700 rounded-full">
                              Scheduled
                            </span>
                          )}
                        </div>
                        <p className="text-xs text-gray-500 mt-0.5">{event.description}</p>
                      </div>
                      <span className="text-xs text-gray-500 whitespace-nowrap ml-4">
                        {event.date}
                      </span>
                    </div>

                    {/* Expanded detail */}
                    {isSelected && (
                      <div className="mt-3 pt-3 border-t border-gray-200 grid grid-cols-2 gap-2 text-xs">
                        {event.result && (
                          <div>
                            <span className="text-gray-500">Result:</span>{" "}
                            <span className="font-medium">{event.result}</span>
                          </div>
                        )}
                        {event.bi_rads !== undefined && (
                          <div className="flex items-center gap-1.5">
                            <span className="text-gray-500">BI-RADS:</span>
                            <span className={`px-1.5 py-0.5 rounded text-white text-[10px] ${biRadsColors[event.bi_rads]}`}>
                              {event.bi_rads}
                            </span>
                          </div>
                        )}
                        {event.modality && (
                          <div>
                            <span className="text-gray-500">Modality:</span>{" "}
                            {event.modality}
                          </div>
                        )}
                        {event.provider && (
                          <div>
                            <span className="text-gray-500">Provider:</span>{" "}
                            {event.provider}
                          </div>
                        )}
                        {event.risk_score !== undefined && (
                          <div>
                            <span className="text-gray-500">Risk:</span>{" "}
                            <span className="font-medium">
                              {(event.risk_score * 100).toFixed(1)}%
                            </span>
                          </div>
                        )}
                      </div>
                    )}
                  </div>
                </div>
              );
            })}
          </div>
        </div>

        {/* Summary */}
        <div className="mt-8 p-4 bg-white rounded-lg border border-gray-200">
          <h3 className="text-sm font-semibold text-gray-500 mb-2">Journey Summary</h3>
          <div className="grid grid-cols-2 md:grid-cols-4 gap-4 text-center">
            <div>
              <div className="text-2xl font-bold text-blue-600">
                {events.filter((e) => e.type === "screening" && e.status === "completed").length}
              </div>
              <div className="text-xs text-gray-500">Screenings</div>
            </div>
            <div>
              <div className="text-2xl font-bold text-orange-600">
                {riskEvents.length > 0
                  ? `${((riskEvents[riskEvents.length - 1].risk_score || 0) * 100).toFixed(0)}%`
                  : "N/A"}
              </div>
              <div className="text-xs text-gray-500">Current Risk</div>
            </div>
            <div>
              <div className="text-2xl font-bold text-purple-600">
                {events.filter((e) => e.type === "biopsy").length}
              </div>
              <div className="text-xs text-gray-500">Biopsies</div>
            </div>
            <div>
              <div className="text-2xl font-bold text-green-600">
                {events.filter((e) => e.status === "scheduled").length}
              </div>
              <div className="text-xs text-gray-500">Upcoming</div>
            </div>
          </div>
        </div>

        <div className="mt-6">
          <AIInsightsPanel
            feature="Patient Timeline"
            prompt="Analyze a breast cancer screening patient timeline and provide clinical guidance. Cover: recommended screening intervals by age and risk category, significance of BI-RADS assessment categories (0-6), appropriate follow-up for each BI-RADS outcome, when to recommend biopsy vs short-interval follow-up, concordance of imaging and pathology findings, and how prior screening history should inform future scheduling. Include MQSA quality metrics and ACR follow-up guidelines."
            title="AI Timeline Analysis"
          />
        </div>
      </div>
    </div>
  );
}
