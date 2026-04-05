// made by murari ambati
"use client";

import { useState, useMemo } from "react";
import { AIInsightsPanel } from "@/components/ai-insights-panel";
import {
  Radiation, AlertTriangle, TrendingUp, Calendar,
  Info, ChevronDown, BarChart3, Shield, Clock, Check,
} from "lucide-react";

interface DoseEvent {
  id: string;
  date: string;
  procedure: string;
  modality: string;
  organDose_mGy: number;
  effectiveDose_mSv: number;
  facility: string;
  notes: string;
}

const DOSE_HISTORY: DoseEvent[] = [
  { id: "e1", date: "2026-02-15", procedure: "Bilateral Screening Mammogram", modality: "2D FFDM", organDose_mGy: 3.7, effectiveDose_mSv: 0.44, facility: "Duke Breast Imaging Center", notes: "Annual screening — BI-RADS 2" },
  { id: "e2", date: "2025-12-11", procedure: "Diagnostic Ultrasound — Right Breast", modality: "US", organDose_mGy: 0, effectiveDose_mSv: 0, facility: "Duke Breast Imaging Center", notes: "Follow-up for BI-RADS 3 finding — no radiation" },
  { id: "e3", date: "2025-11-03", procedure: "Contrast-Enhanced Breast MRI", modality: "MRI", organDose_mGy: 0, effectiveDose_mSv: 0, facility: "Duke Radiology", notes: "High-risk protocol — gadolinium contrast, no radiation" },
  { id: "e4", date: "2025-02-20", procedure: "Bilateral Screening Mammogram", modality: "3D DBT", organDose_mGy: 4.2, effectiveDose_mSv: 0.5, facility: "Duke Breast Imaging Center", notes: "Annual screening with tomosynthesis — BI-RADS 1" },
  { id: "e5", date: "2025-01-15", procedure: "Chest CT — Low Dose", modality: "CT", organDose_mGy: 8.5, effectiveDose_mSv: 1.5, facility: "Duke Medical Center", notes: "Pre-operative assessment — incidental" },
  { id: "e6", date: "2024-03-01", procedure: "Bilateral Screening Mammogram", modality: "3D DBT", organDose_mGy: 4.1, effectiveDose_mSv: 0.49, facility: "Duke Breast Imaging Center", notes: "Annual screening — BI-RADS 2" },
  { id: "e7", date: "2024-01-10", procedure: "Spot Compression Mammogram — Left", modality: "2D FFDM", organDose_mGy: 5.2, effectiveDose_mSv: 0.62, facility: "Duke Breast Imaging Center", notes: "Diagnostic callback — asymmetry resolved, BI-RADS 1" },
  { id: "e8", date: "2023-02-28", procedure: "Bilateral Screening Mammogram", modality: "2D FFDM", organDose_mGy: 3.5, effectiveDose_mSv: 0.42, facility: "Outside Hospital", notes: "Annual screening — BI-RADS 1" },
  { id: "e9", date: "2022-03-15", procedure: "Bilateral Screening Mammogram", modality: "2D FFDM", organDose_mGy: 3.6, effectiveDose_mSv: 0.43, facility: "Outside Hospital", notes: "Annual screening — BI-RADS 2" },
  { id: "e10", date: "2021-04-02", procedure: "Bilateral Screening Mammogram", modality: "2D FFDM", organDose_mGy: 3.4, effectiveDose_mSv: 0.41, facility: "Outside Hospital", notes: "Baseline mammogram — BI-RADS 1" },
];

// ACR dose reference levels
const DRL_MAMMOGRAM_mGy = 6.0;
const DRL_DBT_mGy = 6.5;
const LIFETIME_CONCERN_mSv = 100;
const ANNUAL_PUBLIC_LIMIT_mSv = 1.0;

export default function DoseTrackerPage() {
  const [expandedId, setExpandedId] = useState<string | null>(null);
  const [timeRange, setTimeRange] = useState<"1y" | "3y" | "5y" | "all">("all");

  const filteredHistory = useMemo(() => {
    const now = new Date("2026-03-22");
    const cutoff = new Date(now);
    if (timeRange === "1y") cutoff.setFullYear(cutoff.getFullYear() - 1);
    else if (timeRange === "3y") cutoff.setFullYear(cutoff.getFullYear() - 3);
    else if (timeRange === "5y") cutoff.setFullYear(cutoff.getFullYear() - 5);
    else cutoff.setFullYear(2000);
    return DOSE_HISTORY.filter(e => new Date(e.date) >= cutoff);
  }, [timeRange]);

  const stats = useMemo(() => {
    const totalEffective = DOSE_HISTORY.reduce((a, e) => a + e.effectiveDose_mSv, 0);
    const totalOrgan = DOSE_HISTORY.reduce((a, e) => a + e.organDose_mGy, 0);
    const mammos = DOSE_HISTORY.filter(e => e.modality.includes("FFDM") || e.modality.includes("DBT"));
    const avgMammoDose = mammos.length ? mammos.reduce((a, e) => a + e.organDose_mGy, 0) / mammos.length : 0;
    const yearlyDoses: Record<string, number> = {};
    DOSE_HISTORY.forEach(e => {
      const year = e.date.slice(0, 4);
      yearlyDoses[year] = (yearlyDoses[year] || 0) + e.effectiveDose_mSv;
    });
    const procedures = DOSE_HISTORY.length;
    const noRadiation = DOSE_HISTORY.filter(e => e.effectiveDose_mSv === 0).length;

    return { totalEffective, totalOrgan, avgMammoDose, yearlyDoses, procedures, noRadiation };
  }, []);

  const modalityColor = (mod: string) => {
    if (mod.includes("FFDM")) return "bg-blue-100 text-blue-700";
    if (mod.includes("DBT")) return "bg-indigo-100 text-indigo-700";
    if (mod === "CT") return "bg-orange-100 text-orange-700";
    if (mod === "MRI") return "bg-green-100 text-green-700";
    if (mod === "US") return "bg-cyan-100 text-cyan-700";
    return "bg-gray-100 text-gray-700";
  };

  const doseStatus = (organ_mGy: number, modality: string) => {
    if (organ_mGy === 0) return { label: "No radiation", color: "text-green-600" };
    const drl = modality.includes("DBT") ? DRL_DBT_mGy : DRL_MAMMOGRAM_mGy;
    const ratio = organ_mGy / drl;
    if (ratio <= 0.7) return { label: "Well below DRL", color: "text-green-600" };
    if (ratio <= 1.0) return { label: "Below DRL", color: "text-blue-600" };
    return { label: "Above DRL — review", color: "text-red-600" };
  };

  return (
    <div className="container mx-auto px-4 py-8">
      <div className="max-w-5xl mx-auto">
        <div className="mb-6">
          <h1 className="text-2xl font-bold flex items-center gap-2">
            <Radiation className="h-6 w-6 text-amber-600" />
            Cumulative Radiation Dose Tracker
          </h1>
          <p className="text-sm text-gray-500 mt-1">
            Track lifetime breast imaging radiation exposure against ACR Diagnostic Reference Levels (DRLs) and ALARA principles
          </p>
        </div>

        {/* Summary cards */}
        <div className="grid grid-cols-5 gap-3 mb-6">
          <div className="p-3 bg-white rounded-lg border border-gray-200 text-center">
            <div className="text-2xl font-bold text-amber-600">{stats.totalEffective.toFixed(2)}</div>
            <div className="text-xs text-gray-500">Total mSv (effective)</div>
          </div>
          <div className="p-3 bg-white rounded-lg border border-gray-200 text-center">
            <div className="text-2xl font-bold text-blue-600">{stats.totalOrgan.toFixed(1)}</div>
            <div className="text-xs text-gray-500">Total mGy (organ)</div>
          </div>
          <div className="p-3 bg-white rounded-lg border border-gray-200 text-center">
            <div className="text-2xl font-bold text-green-600">{stats.avgMammoDose.toFixed(1)}</div>
            <div className="text-xs text-gray-500">Avg Mammo mGy</div>
          </div>
          <div className="p-3 bg-white rounded-lg border border-gray-200 text-center">
            <div className="text-2xl font-bold text-gray-900">{stats.procedures}</div>
            <div className="text-xs text-gray-500">Total Procedures</div>
          </div>
          <div className="p-3 bg-white rounded-lg border border-gray-200 text-center">
            <div className="text-2xl font-bold text-cyan-600">{stats.noRadiation}</div>
            <div className="text-xs text-gray-500">Zero-Dose (MRI/US)</div>
          </div>
        </div>

        {/* Lifetime dose bar */}
        <div className="mb-6 p-4 bg-white rounded-lg border border-gray-200">
          <div className="flex items-center justify-between mb-2">
            <h3 className="text-xs font-semibold text-gray-600 uppercase flex items-center gap-1">
              <Shield className="h-3.5 w-3.5" /> Lifetime Cumulative Effective Dose
            </h3>
            <span className="text-xs text-gray-500">{stats.totalEffective.toFixed(2)} / {LIFETIME_CONCERN_mSv} mSv</span>
          </div>
          <div className="h-4 bg-gray-100 rounded-full overflow-hidden relative">
            <div className="h-full bg-gradient-to-r from-green-400 via-yellow-400 to-red-400 rounded-full transition-all"
              style={{ width: `${Math.min((stats.totalEffective / LIFETIME_CONCERN_mSv) * 100, 100)}%` }} />
            <div className="absolute right-0 top-0 bottom-0 flex items-center pr-2 text-[10px] text-gray-500">
              {((stats.totalEffective / LIFETIME_CONCERN_mSv) * 100).toFixed(2)}%
            </div>
          </div>
          <div className="flex justify-between mt-1 text-[10px] text-gray-400">
            <span>0 mSv</span>
            <span>Negligible risk zone (&lt;50 mSv)</span>
            <span>100 mSv concern level</span>
          </div>
        </div>

        {/* Time filter */}
        <div className="flex gap-1 mb-4">
          {(["1y", "3y", "5y", "all"] as const).map(r => (
            <button key={r} onClick={() => setTimeRange(r)}
              className={`px-3 py-1.5 text-xs rounded-lg ${timeRange === r ? "bg-amber-600 text-white" : "bg-white border border-gray-200 hover:bg-gray-50"}`}>
              {r === "all" ? "All Time" : r}
            </button>
          ))}
        </div>

        <div className="grid grid-cols-12 gap-6">
          {/* Dose history */}
          <div className="col-span-8">
            <div className="space-y-2">
              {filteredHistory.map(event => {
                const status = doseStatus(event.organDose_mGy, event.modality);
                const isExpanded = expandedId === event.id;
                return (
                  <div key={event.id}
                    onClick={() => setExpandedId(isExpanded ? null : event.id)}
                    className="p-3 bg-white rounded-lg border border-gray-200 cursor-pointer hover:border-gray-300 transition-colors">
                    <div className="flex items-start gap-3">
                      <div className="mt-0.5">
                        <Radiation className={`h-4 w-4 ${event.effectiveDose_mSv > 0 ? "text-amber-500" : "text-green-500"}`} />
                      </div>
                      <div className="flex-1">
                        <div className="flex items-center gap-2 mb-1">
                          <h4 className="text-sm font-medium">{event.procedure}</h4>
                          <span className={`text-[10px] px-1.5 py-0.5 rounded ${modalityColor(event.modality)}`}>{event.modality}</span>
                        </div>
                        <div className="flex items-center gap-4 text-[10px] text-gray-500">
                          <span className="flex items-center gap-1"><Calendar className="h-2.5 w-2.5" /> {event.date}</span>
                          <span>{event.facility}</span>
                          <span className={status.color}>{status.label}</span>
                        </div>
                      </div>
                      <div className="text-right flex-shrink-0">
                        {event.effectiveDose_mSv > 0 ? (
                          <>
                            <div className="text-sm font-bold text-amber-600">{event.organDose_mGy} mGy</div>
                            <div className="text-[10px] text-gray-500">{event.effectiveDose_mSv} mSv</div>
                          </>
                        ) : (
                          <div className="text-sm font-medium text-green-600">0 dose</div>
                        )}
                      </div>
                    </div>

                    {isExpanded && (
                      <div className="mt-3 pt-3 border-t border-gray-100">
                        <div className="grid grid-cols-3 gap-2 text-xs mb-2">
                          <div className="p-2 bg-gray-50 rounded">
                            <span className="text-gray-500">Organ Dose:</span>
                            <span className="ml-1 font-mono">{event.organDose_mGy} mGy</span>
                          </div>
                          <div className="p-2 bg-gray-50 rounded">
                            <span className="text-gray-500">Effective Dose:</span>
                            <span className="ml-1 font-mono">{event.effectiveDose_mSv} mSv</span>
                          </div>
                          <div className="p-2 bg-gray-50 rounded">
                            <span className="text-gray-500">Modality:</span>
                            <span className="ml-1">{event.modality}</span>
                          </div>
                        </div>
                        <div className="p-2 bg-gray-50 rounded text-xs">
                          <span className="text-gray-500">Notes:</span>
                          <span className="ml-1 text-gray-700">{event.notes}</span>
                        </div>
                        {event.organDose_mGy > 0 && (
                          <div className="mt-2 p-2 bg-blue-50 border border-blue-200 rounded text-xs text-blue-700">
                            <Info className="h-3 w-3 inline mr-1" />
                            DRL comparison: {event.organDose_mGy} mGy vs {event.modality.includes("DBT") ? DRL_DBT_mGy : DRL_MAMMOGRAM_mGy} mGy reference
                            ({((event.organDose_mGy / (event.modality.includes("DBT") ? DRL_DBT_mGy : DRL_MAMMOGRAM_mGy)) * 100).toFixed(0)}% of DRL)
                          </div>
                        )}
                      </div>
                    )}
                  </div>
                );
              })}
            </div>
          </div>

          {/* Sidebar */}
          <div className="col-span-4 space-y-4">
            {/* Yearly breakdown */}
            <div className="p-4 bg-white rounded-lg border border-gray-200">
              <h4 className="text-xs font-semibold text-gray-600 uppercase mb-3 flex items-center gap-1">
                <BarChart3 className="h-3.5 w-3.5" /> Annual Effective Dose
              </h4>
              <div className="space-y-2">
                {Object.entries(stats.yearlyDoses).sort(([a], [b]) => b.localeCompare(a)).map(([year, dose]) => (
                  <div key={year} className="text-xs">
                    <div className="flex justify-between mb-0.5">
                      <span className="text-gray-600">{year}</span>
                      <span className={`font-mono ${dose > ANNUAL_PUBLIC_LIMIT_mSv ? "text-amber-600" : "text-green-600"}`}>{dose.toFixed(2)} mSv</span>
                    </div>
                    <div className="h-1.5 bg-gray-100 rounded-full overflow-hidden">
                      <div className={`h-full rounded-full ${dose > ANNUAL_PUBLIC_LIMIT_mSv ? "bg-amber-400" : "bg-green-400"}`}
                        style={{ width: `${Math.min((dose / 2.5) * 100, 100)}%` }} />
                    </div>
                  </div>
                ))}
              </div>
              <div className="mt-2 flex justify-between text-[10px] text-gray-400 border-t border-gray-100 pt-2">
                <span>Public limit: {ANNUAL_PUBLIC_LIMIT_mSv} mSv/yr</span>
                <span>Occupational: 20 mSv/yr</span>
              </div>
            </div>

            {/* ALARA info */}
            <div className="p-4 bg-white rounded-lg border border-gray-200">
              <h4 className="text-xs font-semibold text-gray-600 uppercase mb-3 flex items-center gap-1">
                <Shield className="h-3.5 w-3.5" /> Dose Optimization
              </h4>
              <div className="space-y-2 text-xs">
                <div className="flex justify-between p-2 bg-green-50 border border-green-200 rounded">
                  <span>ALARA Principle</span>
                  <span className="text-green-700 font-medium flex items-center gap-1">Maintained <Check className="h-3 w-3" /></span>
                </div>
                <div className="flex justify-between p-2 bg-green-50 border border-green-200 rounded">
                  <span>All exams below DRL</span>
                  <span className="text-green-700 font-medium flex items-center gap-1">Yes <Check className="h-3 w-3" /></span>
                </div>
                <div className="flex justify-between p-2 bg-blue-50 border border-blue-200 rounded">
                  <span>Non-ionizing alternatives</span>
                  <span className="text-blue-700 font-medium">{stats.noRadiation} exams</span>
                </div>
                <div className="p-2 bg-amber-50 border border-amber-200 rounded">
                  <p className="text-amber-700">
                    Average screening mammogram delivers ~0.4 mSv — equivalent to ~7 weeks of natural background radiation (3 mSv/yr)
                  </p>
                </div>
              </div>
            </div>

            <AIInsightsPanel
              feature="Cumulative Radiation Dose Tracker"
              prompt={`Analyze the patient's radiation dose history:

Total lifetime effective dose: ${stats.totalEffective.toFixed(2)} mSv across ${stats.procedures} procedures
Total organ dose: ${stats.totalOrgan.toFixed(1)} mGy
Average mammogram dose: ${stats.avgMammoDose.toFixed(1)} mGy
Non-ionizing procedures: ${stats.noRadiation} (MRI/US)
Yearly doses: ${Object.entries(stats.yearlyDoses).map(([y, d]) => `${y}: ${d.toFixed(2)} mSv`).join(", ")}

Dose events: ${DOSE_HISTORY.map(e => `${e.date} ${e.procedure} (${e.organDose_mGy} mGy, ${e.effectiveDose_mSv} mSv)`).join("; ")}

Provide:
1. RISK CONTEXTUALIZATION: put the cumulative dose in context of natural background radiation (3 mSv/yr), airline travel, and BEIR VII attributable risk estimates for breast cancer
2. DRL COMPLIANCE: compare each procedure dose to ACR DRLs — mammogram 6 mGy, DBT 6.5 mGy. flag any above-DRL exposures
3. ALARA ASSESSMENT: evaluate whether non-ionizing alternatives (MRI, US) are being appropriately utilized for this patient's risk profile
4. SCREENING FREQUENCY IMPACT: model cumulative dose under biennial vs annual screening over the next 20 years
5. DOSE REDUCTION OPPORTUNITIES: recommend any applicable dose reduction strategies (breast shields, iterative reconstruction, compressed breast thickness optimization)`}
            />
          </div>
        </div>
      </div>
    </div>
  );
}
