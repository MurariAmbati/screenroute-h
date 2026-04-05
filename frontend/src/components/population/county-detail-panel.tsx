// made by murari ambati
"use client";

import { CountyEpiData } from "./county-map";

function pct(v: number) {
  return `${(v * 100).toFixed(1)}%`;
}

function Section({
  title,
  children,
}: {
  title: string;
  children: React.ReactNode;
}) {
  return (
    <div>
      <h4 className="text-xs font-semibold uppercase tracking-wider text-gray-400 mb-2">
        {title}
      </h4>
      <div className="grid grid-cols-2 sm:grid-cols-3 gap-2">{children}</div>
    </div>
  );
}

function Stat({
  label,
  value,
  highlight,
}: {
  label: string;
  value: string;
  highlight?: "good" | "warn" | "bad";
}) {
  const colors = {
    good: "text-emerald-600",
    warn: "text-amber-600",
    bad: "text-red-600",
  };
  return (
    <div className="rounded-lg bg-gray-50 border px-2.5 py-2">
      <p className="text-[10px] text-gray-400 leading-tight mb-0.5">{label}</p>
      <p
        className={`text-sm font-semibold ${
          highlight ? colors[highlight] : "text-gray-900"
        }`}
      >
        {value}
      </p>
    </div>
  );
}

function MiniBar({
  label,
  value,
  max = 1,
  color = "#3b82f6",
}: {
  label: string;
  value: number;
  max?: number;
  color?: string;
}) {
  const width = Math.min(100, (value / max) * 100);
  return (
    <div className="flex items-center gap-2">
      <span className="w-20 text-xs text-gray-500 shrink-0">{label}</span>
      <div className="h-2 flex-1 rounded-full bg-gray-100 overflow-hidden">
        <div
          className="h-full rounded-full transition-all"
          style={{ width: `${width}%`, backgroundColor: color }}
        />
      </div>
      <span className="text-xs font-medium w-12 text-right text-gray-700">
        {pct(value)}
      </span>
    </div>
  );
}

export function CountyDetailPanel({
  county,
  onClose,
}: {
  county: CountyEpiData;
  onClose: () => void;
}) {
  const mammoH =
    county.mammographyRate >= 0.7
      ? "good"
      : county.mammographyRate >= 0.55
      ? "warn"
      : "bad";
  const mortH =
    county.bcMortalityPer100k <= 18
      ? "good"
      : county.bcMortalityPer100k <= 25
      ? "warn"
      : "bad";
  const accessH =
    county.avgTravelTimeMin <= 20
      ? "good"
      : county.avgTravelTimeMin <= 45
      ? "warn"
      : "bad";

  return (
    <div className="rounded-xl border bg-white shadow-lg overflow-hidden">
      {/* Header */}
      <div className="bg-gradient-to-r from-blue-600 to-indigo-600 text-white px-5 py-4">
        <div className="flex items-start justify-between">
          <div>
            <h3 className="text-lg font-bold leading-tight">
              {county.name} County
            </h3>
            <p className="text-blue-100 text-sm mt-0.5">
              {county.stateAbbr} &middot; FIPS {county.fips} &middot;{" "}
              {county.censusArea.toLocaleString()} mi²
            </p>
          </div>
          <button
            onClick={onClose}
            className="text-white/70 hover:text-white text-xl leading-none"
          >
            ×
          </button>
        </div>
        <div className="flex gap-4 mt-3 text-sm">
          <span>
            Pop: <strong>{county.population.toLocaleString()}</strong>
          </span>
          <span>
            Median Age: <strong>{county.medianAge}</strong>
          </span>
          <span>
            Income: <strong>${(county.medianIncome / 1000).toFixed(0)}k</strong>
          </span>
        </div>
      </div>

      <div className="p-5 space-y-5 max-h-[60vh] overflow-y-auto">
        {/* Demographics */}
        <Section title="Demographics & Risk Profile">
          <Stat label="% Female" value={pct(county.pctFemale)} />
          <Stat label="% Over 40" value={pct(county.pctOver40)} />
          <Stat label="% Over 50" value={pct(county.pctOver50)} />
          <Stat label="% Uninsured" value={pct(county.pctUninsured)} highlight={county.pctUninsured > 0.12 ? "bad" : county.pctUninsured > 0.08 ? "warn" : "good"} />
          <Stat label="% Rural" value={pct(county.pctRural)} />
          <Stat label="Avg BMI" value={county.avgBMI.toFixed(1)} highlight={county.avgBMI > 30 ? "bad" : county.avgBMI > 27 ? "warn" : "good"} />
          <Stat label="High-Risk %" value={pct(county.highRiskPct)} />
          <Stat label="BRCA Prevalence" value={pct(county.brca12Prevalence)} />
          <Stat label="HRT Use" value={pct(county.hrtUseRate)} />
        </Section>

        {/* Race/Ethnicity */}
        <div>
          <h4 className="text-xs font-semibold uppercase tracking-wider text-gray-400 mb-2">
            Race / Ethnicity
          </h4>
          <div className="space-y-1.5">
            <MiniBar label="White" value={county.pctWhite} color="#6366f1" />
            <MiniBar label="Black" value={county.pctBlack} color="#8b5cf6" />
            <MiniBar label="Hispanic" value={county.pctHispanic} color="#ec4899" />
            <MiniBar label="Asian/PI" value={county.pctAsian} color="#14b8a6" />
            <MiniBar label="Native" value={county.pctNative} color="#f59e0b" />
          </div>
        </div>

        {/* Screening */}
        <Section title="Screening Metrics">
          <Stat label="Mammography Rate" value={pct(county.mammographyRate)} highlight={mammoH as any} />
          <Stat label="Age 40-49 Rate" value={pct(county.mammographyRateAge4049)} />
          <Stat label="Age 50-74 Rate" value={pct(county.mammographyRateAge5074)} />
          <Stat label="CBE Rate" value={pct(county.cbtRate)} />
          <Stat label="MRI Supplement" value={pct(county.mriSupplementalRate)} />
          <Stat label="Digital Mammo" value={pct(county.digitalMammoRate)} />
          <Stat label="Tomosynthesis" value={pct(county.tomoRate)} />
        </Section>

        {/* Cancer Epidemiology */}
        <Section title="Cancer Epidemiology">
          <Stat label="Incidence /100k" value={county.bcIncidencePer100k.toFixed(1)} />
          <Stat label="Mortality /100k" value={county.bcMortalityPer100k.toFixed(1)} highlight={mortH as any} />
          <Stat label="5yr Survival" value={pct(county.bcSurvival5yr)} highlight={county.bcSurvival5yr >= 0.9 ? "good" : county.bcSurvival5yr >= 0.85 ? "warn" : "bad"} />
          <Stat label="Early Stage" value={pct(county.earlyStageRate)} />
          <Stat label="Late Stage" value={pct(county.lateStageRate)} highlight={county.lateStageRate > 0.35 ? "bad" : county.lateStageRate > 0.28 ? "warn" : "good"} />
          <Stat label="DCIS" value={pct(county.dcisRate)} />
          <Stat label="Invasive" value={pct(county.invasiveRate)} />
        </Section>

        {/* Molecular Subtypes */}
        <Section title="Molecular Subtypes">
          <Stat label="ER+" value={pct(county.erPositiveRate)} />
          <Stat label="HER2+" value={pct(county.herPositiveRate)} />
          <Stat label="Triple Negative" value={pct(county.tripleNegativeRate)} highlight={county.tripleNegativeRate > 0.15 ? "bad" : "good"} />
        </Section>

        {/* Risk Assessment */}
        <Section title="Risk Assessment">
          <Stat label="Avg Gail Risk" value={`${county.avgGailRisk}%`} />
          <Stat label="Avg TC Risk" value={`${county.avgTyrerCuzickRisk}%`} />
          <Stat label="High-Risk Pop" value={pct(county.highRiskPct)} />
        </Section>

        {/* Access & Quality */}
        <Section title="Access & Quality">
          <Stat label="Facilities /100k" value={county.facilitiesPer100k.toFixed(1)} />
          <Stat label="Radiologists /100k" value={county.radiologistsPer100k.toFixed(1)} />
          <Stat label="Avg Travel" value={`${county.avgTravelTimeMin} min`} highlight={accessH as any} />
          <Stat label="Wait Time" value={`${county.avgWaitDays} days`} />
          <Stat label="Recall Rate" value={pct(county.recallRate)} />
          <Stat label="PPV1" value={pct(county.ppv1)} />
          <Stat label="PPV2" value={pct(county.ppv2)} />
          <Stat label="Biopsy Rate" value={pct(county.biopsyRate)} />
          <Stat label="Cancer Detect" value={`${county.cdRate}/1k`} />
        </Section>

        {/* ScreenRoute Projections */}
        <div className="rounded-lg bg-gradient-to-r from-blue-50 to-indigo-50 border border-blue-200 p-4">
          <h4 className="text-xs font-semibold uppercase tracking-wider text-blue-600 mb-3">
            ScreenRoute Policy Projections
          </h4>
          <div className="grid grid-cols-2 gap-3">
            <div>
              <p className="text-[10px] text-gray-500">Δ Sensitivity</p>
              <p className="text-sm font-semibold text-emerald-600">
                +{pct(county.srDeltaSensitivity)}
              </p>
            </div>
            <div>
              <p className="text-[10px] text-gray-500">Δ Specificity</p>
              <p className="text-sm font-semibold text-emerald-600">
                +{pct(county.srDeltaSpecificity)}
              </p>
            </div>
            <div>
              <p className="text-[10px] text-gray-500">Δ Cost</p>
              <p className="text-sm font-semibold text-emerald-600">
                {pct(county.srDeltaCost)} (savings)
              </p>
            </div>
            <div>
              <p className="text-[10px] text-gray-500">Add'l Cancers Detected</p>
              <p className="text-sm font-semibold text-emerald-600">
                +{county.srDeltaCancersDetected}/yr
              </p>
            </div>
            <div>
              <p className="text-[10px] text-gray-500">Δ Overdiagnosis</p>
              <p className="text-sm font-semibold text-emerald-600">
                {pct(county.srDeltaOverdiagnosis)}
              </p>
            </div>
            <div>
              <p className="text-[10px] text-gray-500">Projected QALYs</p>
              <p className="text-sm font-semibold text-blue-600">
                +{county.srProjectedQALYs}
              </p>
            </div>
          </div>
          <p className="mt-3 text-xs text-gray-500 leading-relaxed">
            Implementing ScreenRoute's risk-stratified policy in{" "}
            <strong>{county.name} County</strong> is projected to detect{" "}
            {county.srDeltaCancersDetected} additional cancers annually while
            reducing screening costs by {pct(Math.abs(county.srDeltaCost))}.
            Sensitivity improvement of {pct(county.srDeltaSensitivity)} enables
            earlier diagnosis, potentially shifting{" "}
            {pct(county.lateStageRate - 0.05)} of late-stage cases to early stage.
          </p>
        </div>
      </div>
    </div>
  );
}
