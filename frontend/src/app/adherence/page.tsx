// made by murari ambati
"use client";

import { useEffect, useState, useMemo } from "react";
import { useScreeningProfileStore, type ScreeningEvent } from "@/stores/screening-profile-store";
import {
  Calendar, Plus, Trash2, CheckCircle2, AlertTriangle,
  Clock, TrendingUp, BarChart3, Shield, Target, X,
} from "lucide-react";
import { AIInsightsPanel } from "@/components/ai-insights-panel";

const EVENT_TYPES: { value: ScreeningEvent["type"]; label: string }[] = [
  { value: "mammogram", label: "Mammogram" },
  { value: "mri", label: "Breast MRI" },
  { value: "ultrasound", label: "Ultrasound" },
  { value: "biopsy", label: "Biopsy" },
  { value: "genetic_test", label: "Genetic Test" },
  { value: "clinical_exam", label: "Clinical Breast Exam" },
];

const RESULT_OPTIONS: { value: ScreeningEvent["result"]; label: string }[] = [
  { value: "normal", label: "Normal / Negative" },
  { value: "abnormal", label: "Abnormal / Recall" },
  { value: "benign", label: "Benign Finding" },
  { value: "malignant", label: "Malignant / Suspicious" },
  { value: "pending", label: "Pending Results" },
];

const BIRADS_OPTIONS = ["0", "1", "2", "3", "4A", "4B", "4C", "5", "6"];

// Guideline recommendations
interface GuidelineRec {
  org: string;
  mammogramInterval: number; // months
  startAge: number;
  mriRecommended: boolean;
  notes: string;
}

function getGuidelines(age: number, density: string, riskScore: number): GuidelineRec[] {
  const highRisk = riskScore >= 40;
  const denseBreasts = density === "c" || density === "d";
  return [
    { org: "USPSTF", mammogramInterval: age >= 50 ? 24 : 24, startAge: 40, mriRecommended: false, notes: age < 40 ? "Screening not recommended before 40" : age < 50 ? "Individual decision, biennial if screening" : "Biennial mammography 50-74" },
    { org: "ACR", mammogramInterval: 12, startAge: 40, mriRecommended: highRisk || denseBreasts, notes: "Annual mammography from 40; MRI if high-risk or dense" },
    { org: "ACS", mammogramInterval: age >= 55 ? 24 : 12, startAge: 45, mriRecommended: highRisk, notes: age < 45 ? "Optional from 40-44, annual 45-54" : "Annual 45-54, biennial 55+" },
    { org: "NCCN", mammogramInterval: highRisk ? 12 : 12, startAge: highRisk ? 30 : 40, mriRecommended: highRisk, notes: highRisk ? "Annual mammo + MRI starting at 30 for high-risk" : "Annual mammography from 40" },
  ];
}

export default function AdherenceMonitorPage() {
  const store = useScreeningProfileStore();
  const [mounted, setMounted] = useState(false);
  const [showAddModal, setShowAddModal] = useState(false);
  const [newEvent, setNewEvent] = useState<Partial<ScreeningEvent>>({
    type: "mammogram",
    result: "normal",
    date: new Date().toISOString().split("T")[0],
  });

  useEffect(() => {
    store.hydrate();
    setMounted(true);
  }, []); // eslint-disable-line react-hooks/exhaustive-deps

  const adherence = useMemo(() => (mounted ? store.getAdherenceScore() : 0), [mounted, store]);
  const riskScore = useMemo(() => (mounted ? store.getCompositeRiskScore() : 0), [mounted, store]);
  const guidelines = useMemo(() => (mounted ? getGuidelines(store.profile.age, store.profile.breastDensity, riskScore) : []), [mounted, store.profile.age, store.profile.breastDensity, riskScore]);

  const sortedEvents = useMemo(
    () => [...store.screeningEvents].sort((a, b) => new Date(b.date).getTime() - new Date(a.date).getTime()),
    [store.screeningEvents]
  );

  // Gap analysis
  const gaps = useMemo(() => {
    if (sortedEvents.length < 2) return [];
    const result: { from: string; to: string; months: number; type: string }[] = [];
    const mammos = sortedEvents.filter((e) => e.type === "mammogram").reverse();
    for (let i = 1; i < mammos.length; i++) {
      const prev = new Date(mammos[i - 1].date);
      const curr = new Date(mammos[i].date);
      const months = Math.round((curr.getTime() - prev.getTime()) / (30.44 * 24 * 3600 * 1000));
      if (months > 14) { // more than 14 months gap
        result.push({
          from: mammos[i - 1].date,
          to: mammos[i].date,
          months,
          type: "mammogram",
        });
      }
    }
    return result;
  }, [sortedEvents]);

  // Calendar heatmap data (last 5 years)
  const heatmapYears = useMemo(() => {
    const now = new Date();
    const years: { year: number; months: { month: number; events: ScreeningEvent[] }[] }[] = [];
    for (let y = now.getFullYear() - 4; y <= now.getFullYear(); y++) {
      const months = [];
      for (let m = 0; m < 12; m++) {
        const events = store.screeningEvents.filter((e) => {
          const d = new Date(e.date);
          return d.getFullYear() === y && d.getMonth() === m;
        });
        months.push({ month: m, events });
      }
      years.push({ year: y, months });
    }
    return years;
  }, [store.screeningEvents]);

  // Screening costs
  const totalCost = useMemo(() => {
    const costs: Record<string, number> = {
      mammogram: 250, mri: 1200, ultrasound: 350, biopsy: 2500, genetic_test: 3500, clinical_exam: 150,
    };
    return store.screeningEvents.reduce((sum, e) => sum + (costs[e.type] || 0), 0);
  }, [store.screeningEvents]);

  const addEvent = () => {
    if (!newEvent.date || !newEvent.type) return;
    const event: ScreeningEvent = {
      id: crypto.randomUUID(),
      date: newEvent.date,
      type: newEvent.type as ScreeningEvent["type"],
      result: (newEvent.result || "normal") as ScreeningEvent["result"],
      biRads: newEvent.biRads,
      facility: newEvent.facility,
      notes: newEvent.notes,
    };
    store.addScreeningEvent(event);
    setShowAddModal(false);
    setNewEvent({ type: "mammogram", result: "normal", date: new Date().toISOString().split("T")[0] });
  };

  if (!mounted) {
    return <div className="min-h-screen flex items-center justify-center"><div className="h-5 w-5 border-2 border-primary/30 border-t-primary rounded-full animate-spin" /></div>;
  }

  const MONTH_LABELS = ["J", "F", "M", "A", "M", "J", "J", "A", "S", "O", "N", "D"];

  return (
    <div className="container mx-auto px-4 py-8">
      <div className="max-w-7xl mx-auto">
        <div className="flex items-center justify-between mb-6">
          <div>
            <h1 className="text-2xl font-bold flex items-center gap-2">
              <Target className="h-6 w-6 text-blue-600" />
              Screening Adherence Monitor
            </h1>
            <p className="text-gray-500 text-sm mt-1">Track your screening history, monitor adherence, and stay on schedule</p>
          </div>
          <button
            onClick={() => setShowAddModal(true)}
            className="flex items-center gap-2 px-4 py-2 bg-primary text-primary-foreground rounded-lg text-sm font-medium hover:bg-primary/90 transition-colors"
          >
            <Plus className="h-4 w-4" /> Log Screening
          </button>
        </div>

        {/* Top stats */}
        <div className="grid grid-cols-4 gap-4 mb-6">
          <div className="bg-white rounded-xl border border-gray-200 p-4">
            <div className="flex items-center justify-between mb-1">
              <span className="text-xs text-gray-500">Adherence Score</span>
              <Shield className={`h-4 w-4 ${adherence >= 80 ? "text-emerald-600" : adherence >= 50 ? "text-amber-600" : "text-red-600"}`} />
            </div>
            <div className={`text-3xl font-bold ${adherence >= 80 ? "text-emerald-600" : adherence >= 50 ? "text-amber-600" : "text-red-600"}`}>
              {adherence}%
            </div>
            <div className="w-full h-2 bg-gray-100 rounded-full mt-2">
              <div className={`h-full rounded-full transition-all ${adherence >= 80 ? "bg-emerald-500" : adherence >= 50 ? "bg-amber-500" : "bg-red-500"}`} style={{ width: `${adherence}%` }} />
            </div>
          </div>
          <div className="bg-white rounded-xl border border-gray-200 p-4">
            <div className="text-xs text-gray-500 mb-1">Total Screenings</div>
            <div className="text-3xl font-bold text-blue-600">{store.screeningEvents.length}</div>
            <div className="text-xs text-gray-500 mt-1">{store.screeningEvents.filter((e) => e.type === "mammogram").length} mammograms</div>
          </div>
          <div className="bg-white rounded-xl border border-gray-200 p-4">
            <div className="text-xs text-gray-500 mb-1">Screening Gaps</div>
            <div className={`text-3xl font-bold ${gaps.length > 0 ? "text-amber-600" : "text-emerald-600"}`}>{gaps.length}</div>
            <div className="text-xs text-gray-500 mt-1">{gaps.length > 0 ? "Periods exceeding 14 months" : "No significant gaps"}</div>
          </div>
          <div className="bg-white rounded-xl border border-gray-200 p-4">
            <div className="text-xs text-gray-500 mb-1">Cumulative Cost</div>
            <div className="text-3xl font-bold text-gray-900">${totalCost.toLocaleString()}</div>
            <div className="text-xs text-gray-500 mt-1">Estimated screening costs</div>
          </div>
        </div>

        <div className="grid grid-cols-3 gap-6">
          <div className="col-span-2 space-y-6">
            {/* Heatmap calendar */}
            <div className="bg-white rounded-xl border border-gray-200 p-6">
              <h2 className="text-lg font-bold mb-4 flex items-center gap-2">
                <Calendar className="h-5 w-5 text-blue-600" />
                Screening Calendar
              </h2>
              <div className="space-y-2">
                {heatmapYears.map((year) => (
                  <div key={year.year} className="flex items-center gap-2">
                    <span className="text-xs text-gray-500 w-10 text-right">{year.year}</span>
                    <div className="flex gap-1 flex-1">
                      {year.months.map((m) => {
                        const count = m.events.length;
                        const hasAbnormal = m.events.some((e) => e.result === "abnormal" || e.result === "malignant");
                        return (
                          <div
                            key={m.month}
                            className={`flex-1 h-8 rounded-sm flex items-center justify-center text-[9px] font-medium transition-colors ${
                              count === 0
                                ? "bg-gray-50 text-gray-300"
                                : hasAbnormal
                                ? "bg-red-200 text-red-800"
                                : count >= 2
                                ? "bg-emerald-400 text-white"
                                : "bg-emerald-200 text-emerald-800"
                            }`}
                            title={`${MONTH_LABELS[m.month]} ${year.year}: ${count} screening(s)`}
                          >
                            {count > 0 ? count : MONTH_LABELS[m.month]}
                          </div>
                        );
                      })}
                    </div>
                  </div>
                ))}
              </div>
              <div className="flex items-center gap-4 mt-3 text-[10px] text-gray-500">
                <div className="flex items-center gap-1"><div className="w-3 h-3 rounded-sm bg-gray-50 border border-gray-200" />No screening</div>
                <div className="flex items-center gap-1"><div className="w-3 h-3 rounded-sm bg-emerald-200" />1 event</div>
                <div className="flex items-center gap-1"><div className="w-3 h-3 rounded-sm bg-emerald-400" />2+ events</div>
                <div className="flex items-center gap-1"><div className="w-3 h-3 rounded-sm bg-red-200" />Abnormal result</div>
              </div>
            </div>

            {/* Gap analysis */}
            {gaps.length > 0 && (
              <div className="bg-amber-50 rounded-xl border border-amber-200 p-6">
                <h2 className="text-lg font-bold mb-3 flex items-center gap-2 text-amber-800">
                  <AlertTriangle className="h-5 w-5" />
                  Screening Gap Analysis
                </h2>
                <div className="space-y-2">
                  {gaps.map((gap, i) => (
                    <div key={i} className="flex items-center justify-between p-3 rounded-lg bg-white border border-amber-200">
                      <div>
                        <div className="text-sm font-medium">{gap.months}-month gap in {gap.type} screening</div>
                        <div className="text-xs text-gray-500">
                          {new Date(gap.from).toLocaleDateString()} → {new Date(gap.to).toLocaleDateString()}
                        </div>
                      </div>
                      <div className="text-sm font-bold text-amber-600">{gap.months}mo</div>
                    </div>
                  ))}
                </div>
              </div>
            )}

            {/* Screening event log */}
            <div className="bg-white rounded-xl border border-gray-200 p-6">
              <h2 className="text-lg font-bold mb-4 flex items-center gap-2">
                <Clock className="h-5 w-5 text-gray-600" />
                Screening Event Log
              </h2>
              {sortedEvents.length === 0 ? (
                <div className="text-center py-12">
                  <Calendar className="h-12 w-12 text-gray-300 mx-auto mb-3" />
                  <p className="text-gray-500 mb-2">No screening events logged</p>
                  <button
                    onClick={() => setShowAddModal(true)}
                    className="text-sm text-primary font-medium hover:underline"
                  >
                    Log your first screening →
                  </button>
                </div>
              ) : (
                <div className="space-y-2">
                  {sortedEvents.map((event) => (
                    <div key={event.id} className="flex items-center gap-3 p-3 rounded-lg border border-gray-200 hover:bg-gray-50 transition-colors">
                      <div className={`h-3 w-3 rounded-full flex-shrink-0 ${
                        event.result === "normal" ? "bg-emerald-500" :
                        event.result === "abnormal" ? "bg-red-500" :
                        event.result === "benign" ? "bg-amber-500" :
                        event.result === "malignant" ? "bg-red-600" : "bg-gray-400"
                      }`} />
                      <div className="flex-1 min-w-0">
                        <div className="flex items-center gap-2">
                          <span className="text-sm font-medium capitalize">{event.type.replace("_", " ")}</span>
                          <span className={`text-[10px] px-1.5 py-0.5 rounded font-medium ${
                            event.result === "normal" ? "bg-emerald-100 text-emerald-700" :
                            event.result === "abnormal" ? "bg-red-100 text-red-700" :
                            event.result === "benign" ? "bg-amber-100 text-amber-700" :
                            event.result === "malignant" ? "bg-red-100 text-red-800" : "bg-gray-100 text-gray-600"
                          }`}>
                            {event.result}
                          </span>
                          {event.biRads && <span className="text-[10px] text-gray-500">BI-RADS {event.biRads}</span>}
                        </div>
                        {event.facility && <div className="text-xs text-gray-500">{event.facility}</div>}
                        {event.notes && <div className="text-xs text-gray-400 mt-0.5">{event.notes}</div>}
                      </div>
                      <span className="text-xs text-gray-400 flex-shrink-0">{new Date(event.date).toLocaleDateString()}</span>
                      <button
                        onClick={() => store.removeScreeningEvent(event.id)}
                        className="text-gray-300 hover:text-red-500 transition-colors flex-shrink-0"
                      >
                        <Trash2 className="h-3.5 w-3.5" />
                      </button>
                    </div>
                  ))}
                </div>
              )}
            </div>
          </div>

          {/* Right sidebar: Guidelines */}
          <div className="space-y-6">
            <div className="bg-white rounded-xl border border-gray-200 p-4 sticky top-20">
              <h2 className="text-lg font-bold mb-3 flex items-center gap-2">
                <BarChart3 className="h-5 w-5 text-violet-600" />
                Guideline Comparison
              </h2>
              <p className="text-xs text-gray-500 mb-4">
                Based on age {store.profile.age}, density BI-RADS {store.profile.breastDensity.toUpperCase()}, risk score {riskScore}
              </p>
              <div className="space-y-3">
                {guidelines.map((g) => (
                  <div key={g.org} className="p-3 rounded-lg border border-gray-200 bg-gray-50">
                    <div className="flex items-center justify-between mb-1">
                      <span className="text-sm font-bold">{g.org}</span>
                      <span className="text-xs bg-blue-100 text-blue-700 px-1.5 py-0.5 rounded font-medium">
                        q{g.mammogramInterval}mo
                      </span>
                    </div>
                    <div className="text-xs text-gray-600 mb-2">{g.notes}</div>
                    <div className="flex gap-2">
                      <span className="text-[10px] px-1.5 py-0.5 rounded bg-gray-200 text-gray-600">Start: {g.startAge}</span>
                      {g.mriRecommended && (
                        <span className="text-[10px] px-1.5 py-0.5 rounded bg-violet-100 text-violet-700 font-medium">+ MRI</span>
                      )}
                    </div>
                  </div>
                ))}
              </div>

              {/* Compliance check */}
              <div className="mt-4 pt-4 border-t border-gray-100">
                <h3 className="text-sm font-bold mb-2">Your Status</h3>
                {store.screeningEvents.length === 0 ? (
                  <p className="text-xs text-gray-500">Log screening events to see compliance status</p>
                ) : (
                  <div className="space-y-2">
                    <div className="flex items-center gap-2">
                      {adherence >= 80 ? (
                        <CheckCircle2 className="h-4 w-4 text-emerald-600" />
                      ) : (
                        <AlertTriangle className="h-4 w-4 text-amber-600" />
                      )}
                      <span className="text-xs">
                        {adherence >= 80 ? "On track with most guidelines" : "Below recommended screening frequency"}
                      </span>
                    </div>
                    <div className="text-xs text-gray-500">
                      {store.screeningEvents.length} total events · {gaps.length} gap{gaps.length !== 1 ? "s" : ""} detected
                    </div>
                  </div>
                )}
              </div>
            </div>
          </div>
        </div>

        <div className="mt-6">
          <AIInsightsPanel
            feature="Screening Adherence Monitor"
            prompt={`analyze screening adherence for a ${store.profile.age}-year-old woman with ${store.screeningEvents.length} logged screening events, adherence score ${adherence}%, ${gaps.length} screening gaps, breast density bi-rads ${store.profile.breastDensity}, and composite risk score ${riskScore}. compare her screening pattern to uspstf, acr, acs, and nccn guidelines. provide specific recommendations for optimal screening frequency, discuss the clinical impact of screening gaps on cancer detection (interval cancer rates, stage shift), and quantify the mortality benefit of adherent vs non-adherent screening.`}
            title="AI Adherence Analysis"
          />
        </div>
      </div>

      {/* Add Event Modal */}
      {showAddModal && (
        <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/40">
          <div className="bg-white rounded-2xl shadow-xl max-w-lg w-full mx-4 p-6">
            <div className="flex items-center justify-between mb-4">
              <h3 className="text-lg font-bold">Log Screening Event</h3>
              <button onClick={() => setShowAddModal(false)} className="text-gray-400 hover:text-gray-600">
                <X className="h-5 w-5" />
              </button>
            </div>

            <div className="space-y-4">
              <div>
                <label className="block text-sm font-medium text-gray-700 mb-1">Date</label>
                <input
                  type="date"
                  value={newEvent.date}
                  onChange={(e) => setNewEvent({ ...newEvent, date: e.target.value })}
                  className="w-full px-3 py-2 rounded-lg border border-gray-200 bg-gray-50 text-sm focus:outline-none focus:ring-2 focus:ring-primary/30"
                />
              </div>

              <div className="grid grid-cols-2 gap-4">
                <div>
                  <label className="block text-sm font-medium text-gray-700 mb-1">Type</label>
                  <select
                    value={newEvent.type}
                    onChange={(e) => setNewEvent({ ...newEvent, type: e.target.value as ScreeningEvent["type"] })}
                    className="w-full px-3 py-2 rounded-lg border border-gray-200 bg-gray-50 text-sm focus:outline-none focus:ring-2 focus:ring-primary/30"
                  >
                    {EVENT_TYPES.map((t) => <option key={t.value} value={t.value}>{t.label}</option>)}
                  </select>
                </div>
                <div>
                  <label className="block text-sm font-medium text-gray-700 mb-1">Result</label>
                  <select
                    value={newEvent.result}
                    onChange={(e) => setNewEvent({ ...newEvent, result: e.target.value as ScreeningEvent["result"] })}
                    className="w-full px-3 py-2 rounded-lg border border-gray-200 bg-gray-50 text-sm focus:outline-none focus:ring-2 focus:ring-primary/30"
                  >
                    {RESULT_OPTIONS.map((r) => <option key={r.value} value={r.value}>{r.label}</option>)}
                  </select>
                </div>
              </div>

              {(newEvent.type === "mammogram" || newEvent.type === "ultrasound") && (
                <div>
                  <label className="block text-sm font-medium text-gray-700 mb-1">BI-RADS Assessment</label>
                  <select
                    value={newEvent.biRads || ""}
                    onChange={(e) => setNewEvent({ ...newEvent, biRads: e.target.value })}
                    className="w-full px-3 py-2 rounded-lg border border-gray-200 bg-gray-50 text-sm focus:outline-none focus:ring-2 focus:ring-primary/30"
                  >
                    <option value="">Select BI-RADS...</option>
                    {BIRADS_OPTIONS.map((b) => <option key={b} value={b}>BI-RADS {b}</option>)}
                  </select>
                </div>
              )}

              <div>
                <label className="block text-sm font-medium text-gray-700 mb-1">Facility (optional)</label>
                <input
                  type="text"
                  value={newEvent.facility || ""}
                  onChange={(e) => setNewEvent({ ...newEvent, facility: e.target.value })}
                  placeholder="e.g., Duke Breast Imaging Center"
                  className="w-full px-3 py-2 rounded-lg border border-gray-200 bg-gray-50 text-sm focus:outline-none focus:ring-2 focus:ring-primary/30"
                />
              </div>

              <div>
                <label className="block text-sm font-medium text-gray-700 mb-1">Notes (optional)</label>
                <textarea
                  value={newEvent.notes || ""}
                  onChange={(e) => setNewEvent({ ...newEvent, notes: e.target.value })}
                  rows={2}
                  placeholder="Any additional notes..."
                  className="w-full px-3 py-2 rounded-lg border border-gray-200 bg-gray-50 text-sm focus:outline-none focus:ring-2 focus:ring-primary/30 resize-none"
                />
              </div>
            </div>

            <div className="flex justify-end gap-2 mt-6">
              <button onClick={() => setShowAddModal(false)} className="px-4 py-2 text-sm text-gray-600 hover:text-gray-800">Cancel</button>
              <button
                onClick={addEvent}
                className="flex items-center gap-2 px-4 py-2 bg-primary text-primary-foreground rounded-lg text-sm font-medium hover:bg-primary/90 transition-colors"
              >
                <Plus className="h-4 w-4" />
                Log Event
                <span className="text-xs bg-white/20 px-1.5 py-0.5 rounded">+30 XP</span>
              </button>
            </div>
          </div>
        </div>
      )}
    </div>
  );
}
