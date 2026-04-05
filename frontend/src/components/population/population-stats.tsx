// made by murari ambati
"use client";

import type { CountyEpiData } from "./county-map";

function pct(v: number) {
  return `${(v * 100).toFixed(1)}%`;
}

export function PopulationStats({
  selectedCounty,
}: {
  selectedCounty?: CountyEpiData | null;
}) {
  const c = selectedCounty;

  return (
    <div className="rounded-xl border bg-white shadow-sm p-5">
      <h3 className="mb-1 text-lg font-semibold text-gray-900">
        {c ? `${c.name}, ${c.stateAbbr}` : "National Statistics"}
      </h3>
      {c && (
        <p className="text-xs text-gray-400 mb-3">
          FIPS {c.fips} &middot; Pop {c.population.toLocaleString()} &middot;{" "}
          {c.censusArea.toLocaleString()} mi²
        </p>
      )}
      <div className="space-y-2.5">
        <StatRow
          label="Mammography Rate"
          value={c ? pct(c.mammographyRate) : "66.7%"}
          indicator={c ? (c.mammographyRate >= 0.7 ? "good" : c.mammographyRate >= 0.55 ? "warn" : "bad") : undefined}
        />
        <StatRow
          label="BC Incidence / 100k"
          value={c ? c.bcIncidencePer100k.toFixed(1) : "126.8"}
          subtext={c ? undefined : "national SEER rate"}
        />
        <StatRow
          label="BC Mortality / 100k"
          value={c ? c.bcMortalityPer100k.toFixed(1) : "19.6"}
          indicator={c ? (c.bcMortalityPer100k <= 18 ? "good" : c.bcMortalityPer100k <= 25 ? "warn" : "bad") : undefined}
        />
        <StatRow
          label="Late-Stage Diagnosis"
          value={c ? pct(c.lateStageRate) : "29.8%"}
          indicator={c ? (c.lateStageRate <= 0.28 ? "good" : c.lateStageRate <= 0.35 ? "warn" : "bad") : undefined}
        />
        <StatRow
          label="5yr Survival"
          value={c ? pct(c.bcSurvival5yr) : "90.3%"}
          indicator={c ? (c.bcSurvival5yr >= 0.9 ? "good" : c.bcSurvival5yr >= 0.85 ? "warn" : "bad") : undefined}
        />
        <StatRow
          label="Avg Travel Time"
          value={c ? `${c.avgTravelTimeMin} min` : "24 min"}
          subtext={c ? undefined : "median across all counties"}
          indicator={c ? (c.avgTravelTimeMin <= 20 ? "good" : c.avgTravelTimeMin <= 45 ? "warn" : "bad") : undefined}
        />
        <StatRow
          label="Facilities / 100k"
          value={c ? c.facilitiesPer100k.toFixed(1) : "3.4"}
        />
        <StatRow
          label="Uninsured Rate"
          value={c ? pct(c.pctUninsured) : "10.2%"}
          indicator={c ? (c.pctUninsured <= 0.08 ? "good" : c.pctUninsured <= 0.14 ? "warn" : "bad") : undefined}
        />
      </div>
      {!c && (
        <p className="mt-4 text-xs text-gray-400 italic">
          Click a county on the map to see its specific statistics
        </p>
      )}
    </div>
  );
}

const INDICATOR_COLORS = {
  good: "text-emerald-600",
  warn: "text-amber-600",
  bad: "text-red-600",
};

function StatRow({
  label,
  value,
  subtext,
  indicator,
}: {
  label: string;
  value: string;
  subtext?: string;
  indicator?: "good" | "warn" | "bad";
}) {
  return (
    <div className="flex items-center justify-between py-1 border-b border-gray-50 last:border-0">
      <div>
        <p className="text-sm text-gray-700">{label}</p>
        {subtext && <p className="text-[10px] text-gray-400">{subtext}</p>}
      </div>
      <p className={`font-semibold text-sm ${indicator ? INDICATOR_COLORS[indicator] : "text-gray-900"}`}>
        {value}
      </p>
    </div>
  );
}
