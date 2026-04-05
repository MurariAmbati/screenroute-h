// made by murari ambati
"use client";

import { useEffect, useState, useMemo } from "react";
import { useScreeningProfileStore } from "@/stores/screening-profile-store";
import {
  LineChart, Line, XAxis, YAxis, CartesianGrid, Tooltip, Legend,
  ResponsiveContainer, ReferenceLine, Area, AreaChart,
} from "recharts";
import {
  TrendingUp, Shield, Zap, Info, ChevronDown, ChevronUp,
  AlertTriangle, CheckCircle2,
} from "lucide-react";
import { AIInsightsPanel } from "@/components/ai-insights-panel";

interface InterventionEffect {
  id: string;
  name: string;
  riskReduction: number; // percentage reduction
  description: string;
  evidence: string;
  nnt: number; // number needed to treat
  sideEffects: string;
  category: "pharmacologic" | "surgical" | "screening" | "lifestyle";
}

const INTERVENTION_EFFECTS: InterventionEffect[] = [
  { id: "tamoxifen", name: "Tamoxifen (5yr)", riskReduction: 0.49, description: "Selective estrogen receptor modulator — reduces ER+ breast cancer risk by ~49%", evidence: "NSABP P-1 trial, Fisher et al. JNCI 1998; IBIS-I, Cuzick et al. Lancet 2015", nnt: 48, sideEffects: "Hot flashes, VTE risk (RR 1.93), endometrial cancer (RR 2.53)", category: "pharmacologic" },
  { id: "raloxifene", name: "Raloxifene (5yr)", riskReduction: 0.38, description: "SERM with lower risk profile — reduces invasive breast cancer by ~38%", evidence: "STAR trial, Vogel et al. JAMA 2006; MORE trial, Cummings et al. JAMA 1999", nnt: 56, sideEffects: "Hot flashes, leg cramps, VTE risk (lower than tamoxifen)", category: "pharmacologic" },
  { id: "aromatase", name: "Aromatase Inhibitor", riskReduction: 0.53, description: "Exemestane or anastrozole — greatest risk reduction among chemopreventive agents", evidence: "MAP.3 trial, Goss et al. NEJM 2011; IBIS-II, Cuzick et al. Lancet 2014", nnt: 36, sideEffects: "Musculoskeletal symptoms, bone loss, fracture risk", category: "pharmacologic" },
  { id: "risk_mastectomy", name: "Risk-Reducing Mastectomy", riskReduction: 0.90, description: "Bilateral prophylactic mastectomy — most effective risk reduction available", evidence: "Hartmann et al. NEJM 1999; Rebbeck et al. JCO 2004", nnt: 5, sideEffects: "Surgical complications, body image impact, irreversible", category: "surgical" },
  { id: "oophorectomy", name: "Risk-Reducing Oophorectomy", riskReduction: 0.50, description: "Bilateral salpingo-oophorectomy — reduces risk ~50% in BRCA carriers", evidence: "Rebbeck et al. NEJM 2002; Kauff et al. NEJM 2002", nnt: 11, sideEffects: "Surgical menopause, bone loss, cardiovascular effects", category: "surgical" },
  { id: "mri_screening", name: "Annual MRI Screening", riskReduction: 0.0, description: "Supplemental MRI — improves detection (sensitivity 95%) but doesn't reduce incidence", evidence: "MARIBS study, Leach et al. Lancet 2005; Sardanelli et al. Radiology 2011", nnt: 0, sideEffects: "False positives (15-25% callback rate), cost ($1,000-2,000/study)", category: "screening" },
  { id: "lifestyle", name: "Lifestyle Modification", riskReduction: 0.20, description: "Combined exercise + weight management + alcohol reduction — modest but meaningful", evidence: "WHI Study, Prentice et al. JAMA 2006; WCRF/AICR Continuous Update 2018", nnt: 80, sideEffects: "None — additional cardiovascular and metabolic benefits", category: "lifestyle" },
];

function computeRiskCurves(
  baseRiskScore: number,
  activeInterventions: string[],
  startAge: number
) {
  const data = [];
  // Base annual hazard scaled to risk score
  const baseHazard = 0.001 + (baseRiskScore / 100) * 0.008;

  for (let yr = 0; yr <= 30; yr++) {
    const age = startAge + yr;
    if (age > 85) break;

    // Age-adjusted hazard (increases with age)
    const ageMultiplier = 1 + (age - 40) * 0.02;
    const annualHazard = baseHazard * Math.max(0.5, ageMultiplier);

    // Cumulative risk baseline
    const baselineCumRisk = Math.min(0.95, 1 - Math.pow(1 - annualHazard, yr + 1)) * 100;

    // With interventions
    let totalReduction = 0;
    activeInterventions.forEach((id) => {
      const effect = INTERVENTION_EFFECTS.find((e) => e.id === id);
      if (effect && effect.riskReduction > 0) {
        totalReduction = 1 - (1 - totalReduction) * (1 - effect.riskReduction);
      }
    });
    const reducedCumRisk = baselineCumRisk * (1 - totalReduction);

    // Average population risk for reference
    const avgPopRisk = Math.min(0.95, 1 - Math.pow(1 - 0.0025 * Math.max(0.5, ageMultiplier), yr + 1)) * 100;

    data.push({
      age,
      year: yr,
      baseline: Math.round(baselineCumRisk * 10) / 10,
      withInterventions: Math.round(reducedCumRisk * 10) / 10,
      population: Math.round(avgPopRisk * 10) / 10,
    });
  }
  return data;
}

export default function RiskTrajectoryPage() {
  const store = useScreeningProfileStore();
  const [mounted, setMounted] = useState(false);
  const [expandedIntervention, setExpandedIntervention] = useState<string | null>(null);

  useEffect(() => {
    store.hydrate();
    setMounted(true);
    // Award badge for visiting
    store.addXp(0, "risk_explorer");
  }, []); // eslint-disable-line react-hooks/exhaustive-deps

  const riskScore = useMemo(() => (mounted ? store.getCompositeRiskScore() : 0), [mounted, store]);
  const activeIds = store.interventions.filter((i) => i.active).map((i) => i.id);

  const curveData = useMemo(
    () => computeRiskCurves(riskScore, activeIds, store.profile.age),
    [riskScore, activeIds, store.profile.age]
  );

  // Compute summary stats
  const tenYearBase = curveData.find((d) => d.year === 10)?.baseline || 0;
  const tenYearReduced = curveData.find((d) => d.year === 10)?.withInterventions || 0;
  const lifetimeBase = curveData[curveData.length - 1]?.baseline || 0;
  const lifetimeReduced = curveData[curveData.length - 1]?.withInterventions || 0;
  const absoluteReduction10 = tenYearBase - tenYearReduced;
  const absoluteReductionLife = lifetimeBase - lifetimeReduced;

  if (!mounted) {
    return <div className="min-h-screen flex items-center justify-center"><div className="h-5 w-5 border-2 border-primary/30 border-t-primary rounded-full animate-spin" /></div>;
  }

  return (
    <div className="container mx-auto px-4 py-8">
      <div className="max-w-7xl mx-auto">
        <h1 className="text-2xl font-bold flex items-center gap-2 mb-1">
          <TrendingUp className="h-6 w-6 text-blue-600" />
          Risk Trajectory Engine
        </h1>
        <p className="text-gray-500 text-sm mb-6">
          Toggle interventions to see real-time impact on your cumulative risk curves
        </p>

        {/* Summary cards */}
        <div className="grid grid-cols-4 gap-4 mb-6">
          <div className="bg-white rounded-xl border border-gray-200 p-4">
            <div className="text-xs text-gray-500 mb-1">10-Year Baseline Risk</div>
            <div className="text-2xl font-bold">{tenYearBase.toFixed(1)}%</div>
          </div>
          <div className="bg-white rounded-xl border border-gray-200 p-4">
            <div className="text-xs text-gray-500 mb-1">10-Year With Interventions</div>
            <div className="text-2xl font-bold text-emerald-600">{tenYearReduced.toFixed(1)}%</div>
            {absoluteReduction10 > 0 && (
              <div className="text-xs text-emerald-600 font-medium mt-0.5">↓ {absoluteReduction10.toFixed(1)}% absolute reduction</div>
            )}
          </div>
          <div className="bg-white rounded-xl border border-gray-200 p-4">
            <div className="text-xs text-gray-500 mb-1">Lifetime Baseline Risk</div>
            <div className="text-2xl font-bold">{lifetimeBase.toFixed(1)}%</div>
          </div>
          <div className="bg-white rounded-xl border border-gray-200 p-4">
            <div className="text-xs text-gray-500 mb-1">Lifetime With Interventions</div>
            <div className="text-2xl font-bold text-emerald-600">{lifetimeReduced.toFixed(1)}%</div>
            {absoluteReductionLife > 0 && (
              <div className="text-xs text-emerald-600 font-medium mt-0.5">↓ {absoluteReductionLife.toFixed(1)}% absolute reduction</div>
            )}
          </div>
        </div>

        <div className="grid grid-cols-3 gap-6">
          {/* Chart */}
          <div className="col-span-2 space-y-6">
            <div className="bg-white rounded-xl border border-gray-200 p-6">
              <h2 className="text-lg font-bold mb-4">Cumulative Risk Over Time</h2>
              <ResponsiveContainer width="100%" height={400}>
                <AreaChart data={curveData} margin={{ top: 10, right: 30, left: 10, bottom: 10 }}>
                  <CartesianGrid strokeDasharray="3 3" stroke="#f0f0f0" />
                  <XAxis dataKey="age" label={{ value: "Age", position: "insideBottom", offset: -5 }} tick={{ fontSize: 12 }} />
                  <YAxis label={{ value: "Cumulative Risk (%)", angle: -90, position: "insideLeft", offset: 10 }} tick={{ fontSize: 12 }} />
                  <Tooltip
                    formatter={(value: number, name: string) => [`${value.toFixed(1)}%`, name === "baseline" ? "Your Baseline" : name === "withInterventions" ? "With Interventions" : "Population Average"]}
                    labelFormatter={(label) => `Age ${label}`}
                  />
                  <Legend />
                  <ReferenceLine y={20} stroke="#ef4444" strokeDasharray="5 5" label={{ value: "High Risk (20%)", position: "right", fontSize: 10 }} />
                  <Area type="monotone" dataKey="population" stroke="#94a3b8" fill="#f1f5f9" strokeWidth={1} name="Population Average" strokeDasharray="5 5" fillOpacity={0.3} />
                  <Area type="monotone" dataKey="baseline" stroke="#ef4444" fill="#fef2f2" strokeWidth={2} name="Your Baseline" fillOpacity={0.3} />
                  {activeIds.length > 0 && (
                    <Area type="monotone" dataKey="withInterventions" stroke="#10b981" fill="#ecfdf5" strokeWidth={2.5} name="With Interventions" fillOpacity={0.4} />
                  )}
                </AreaChart>
              </ResponsiveContainer>
              <div className="flex items-center gap-2 mt-2 text-xs text-gray-500">
                <Info className="h-3.5 w-3.5" />
                Red dashed line = NCCN high-risk threshold (≥20% lifetime risk → recommend MRI screening)
              </div>
            </div>

            {/* Clinical thresholds */}
            <div className="bg-white rounded-xl border border-gray-200 p-6">
              <h2 className="text-lg font-bold mb-4">Clinical Decision Thresholds</h2>
              <div className="space-y-3">
                {[
                  { threshold: 20, label: "Annual MRI Screening", desc: "NCCN recommends annual breast MRI for women with ≥20% lifetime risk", met: lifetimeBase >= 20 },
                  { threshold: 1.67, label: "Chemoprevention Eligible", desc: "USPSTF recommends discussing risk-reducing medications for 5-year risk ≥1.67%", met: tenYearBase / 2 >= 1.67 },
                  { threshold: 15, label: "Enhanced Surveillance", desc: "ACS recommends enhanced screening for 15-20% lifetime risk", met: lifetimeBase >= 15 },
                  { threshold: 12, label: "Average Risk Protocol", desc: "Standard biennial mammography from age 50 (USPSTF) or 40 (ACR)", met: lifetimeBase < 15 },
                ].map((t) => (
                  <div key={t.label} className={`flex items-start gap-3 p-3 rounded-lg border ${t.met ? "bg-amber-50 border-amber-200" : "bg-gray-50 border-gray-200"}`}>
                    {t.met ? <AlertTriangle className="h-4 w-4 text-amber-600 mt-0.5 flex-shrink-0" /> : <CheckCircle2 className="h-4 w-4 text-gray-400 mt-0.5 flex-shrink-0" />}
                    <div>
                      <div className="text-sm font-medium">{t.label}</div>
                      <div className="text-xs text-gray-500">{t.desc}</div>
                    </div>
                  </div>
                ))}
              </div>
            </div>
          </div>

          {/* Intervention toggles */}
          <div className="space-y-4">
            <div className="bg-white rounded-xl border border-gray-200 p-4 sticky top-20">
              <h2 className="text-lg font-bold mb-3 flex items-center gap-2">
                <Zap className="h-5 w-5 text-amber-500" />
                Interventions
              </h2>
              <p className="text-xs text-gray-500 mb-4">Toggle to see impact on risk curves</p>

              <div className="space-y-2">
                {INTERVENTION_EFFECTS.map((effect) => {
                  const isActive = store.interventions.find((i) => i.id === effect.id)?.active || false;
                  const isExpanded = expandedIntervention === effect.id;
                  return (
                    <div key={effect.id} className={`rounded-lg border transition-colors ${isActive ? "border-emerald-200 bg-emerald-50" : "border-gray-200 bg-white"}`}>
                      <div className="flex items-center gap-2 p-3">
                        <button
                          onClick={() => store.toggleIntervention(effect.id)}
                          className={`h-5 w-5 rounded flex items-center justify-center flex-shrink-0 border-2 transition-colors ${
                            isActive ? "bg-emerald-500 border-emerald-500 text-white" : "border-gray-300"
                          }`}
                        >
                          {isActive && <CheckCircle2 className="h-3 w-3" />}
                        </button>
                        <div className="flex-1 min-w-0">
                          <div className="text-sm font-medium">{effect.name}</div>
                          {effect.riskReduction > 0 && (
                            <div className="text-xs text-emerald-600 font-medium">↓ {Math.round(effect.riskReduction * 100)}% risk reduction</div>
                          )}
                        </div>
                        <button
                          onClick={() => setExpandedIntervention(isExpanded ? null : effect.id)}
                          className="text-gray-400 hover:text-gray-600 flex-shrink-0"
                        >
                          {isExpanded ? <ChevronUp className="h-4 w-4" /> : <ChevronDown className="h-4 w-4" />}
                        </button>
                      </div>
                      {isExpanded && (
                        <div className="px-3 pb-3 ml-7 space-y-2 text-xs text-gray-600">
                          <p>{effect.description}</p>
                          <div>
                            <span className="font-semibold">Evidence:</span> {effect.evidence}
                          </div>
                          {effect.nnt > 0 && (
                            <div>
                              <span className="font-semibold">NNT:</span> {effect.nnt} (number needed to treat to prevent 1 cancer)
                            </div>
                          )}
                          <div>
                            <span className="font-semibold">Side Effects:</span> {effect.sideEffects}
                          </div>
                          <div className="inline-block px-2 py-0.5 rounded bg-gray-100 text-gray-500 capitalize text-[10px] font-medium">
                            {effect.category}
                          </div>
                        </div>
                      )}
                    </div>
                  );
                })}
              </div>

              {/* Impact summary */}
              {activeIds.length > 0 && (
                <div className="mt-4 p-3 rounded-lg bg-emerald-100 border border-emerald-200">
                  <div className="text-xs font-bold text-emerald-800 mb-1">Combined Impact</div>
                  <div className="text-lg font-bold text-emerald-700">↓ {absoluteReduction10.toFixed(1)}%</div>
                  <div className="text-xs text-emerald-600">10-year absolute risk reduction</div>
                  <div className="text-lg font-bold text-emerald-700 mt-1">↓ {absoluteReductionLife.toFixed(1)}%</div>
                  <div className="text-xs text-emerald-600">Lifetime absolute risk reduction</div>
                </div>
              )}
            </div>
          </div>
        </div>

        <div className="mt-6">
          <AIInsightsPanel
            feature="Risk Trajectory Engine — personalized cumulative risk modeling with intervention impact analysis"
            prompt={`analyze risk trajectory for a ${store.profile.age}-year-old woman with composite risk score ${riskScore}/100, breast density bi-rads ${store.profile.breastDensity}, ${store.profile.brca1 ? "brca1 positive" : store.profile.brca2 ? "brca2 positive" : "no brca mutations"}, ${store.profile.familyMembers.filter(f => f.cancer).length} first/second-degree relatives with cancer. active interventions: ${activeIds.length > 0 ? activeIds.join(", ") : "none"}. baseline 10-year risk: ${tenYearBase.toFixed(1)}%, lifetime risk: ${lifetimeBase.toFixed(1)}%. provide specific guidance on optimal intervention combinations, expected risk reduction magnitudes with confidence intervals, and screening protocol recommendations based on these risk levels.`}
            title="AI Risk Trajectory Analysis"
          />
        </div>
      </div>
    </div>
  );
}
