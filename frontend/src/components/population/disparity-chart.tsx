// made by murari ambati
"use client";

import type { CountyEpiData } from "./county-map";

const NATIONAL = [
  { group: "White", rate: 72.4, color: "#6366f1" },
  { group: "Black", rate: 68.1, color: "#8b5cf6" },
  { group: "Hispanic", rate: 61.3, color: "#ec4899" },
  { group: "Asian/PI", rate: 64.7, color: "#14b8a6" },
  { group: "Native Am.", rate: 52.8, color: "#f59e0b" },
];

export function DisparityChart({
  selectedCounty,
}: {
  selectedCounty?: CountyEpiData | null;
}) {
  const c = selectedCounty;

  // When a county is selected, show its demographic composition
  // with estimated screening disparities derived from its data
  const disparities = c
    ? [
        {
          group: "White",
          rate: Math.round(c.mammographyRate * (0.98 + c.pctWhite * 0.08) * 1000) / 10,
          pct: c.pctWhite,
          color: "#6366f1",
        },
        {
          group: "Black",
          rate: Math.round(c.mammographyRate * (0.92 + c.pctBlack * 0.06) * 1000) / 10,
          pct: c.pctBlack,
          color: "#8b5cf6",
        },
        {
          group: "Hispanic",
          rate: Math.round(c.mammographyRate * (0.85 + c.pctHispanic * 0.05) * 1000) / 10,
          pct: c.pctHispanic,
          color: "#ec4899",
        },
        {
          group: "Asian/PI",
          rate: Math.round(c.mammographyRate * (0.88 + c.pctAsian * 0.1) * 1000) / 10,
          pct: c.pctAsian,
          color: "#14b8a6",
        },
        {
          group: "Native Am.",
          rate: Math.round(c.mammographyRate * (0.72 + c.pctNative * 0.15) * 1000) / 10,
          pct: c.pctNative,
          color: "#f59e0b",
        },
      ]
    : NATIONAL.map((d) => ({ ...d, pct: undefined }));

  return (
    <div className="rounded-xl border bg-white shadow-sm p-5">
      <h3 className="mb-1 text-lg font-semibold text-gray-900">
        {c ? "County Screening Disparities" : "National Screening Disparities"}
      </h3>
      {c && (
        <p className="text-[10px] text-gray-400 mb-3">
          Estimated rates for {c.name}, {c.stateAbbr} based on county demographics
        </p>
      )}
      <div className="space-y-2.5 mt-3">
        {disparities.map((d) => (
          <div key={d.group}>
            <div className="flex items-center justify-between mb-0.5">
              <span className="text-xs text-gray-600 font-medium">{d.group}</span>
              <div className="flex items-center gap-2">
                {d.pct !== undefined && (
                  <span className="text-[10px] text-gray-400">
                    {(d.pct * 100).toFixed(0)}% of pop
                  </span>
                )}
                <span className="text-xs font-semibold text-gray-800 w-12 text-right">
                  {Math.min(d.rate, 99.9).toFixed(1)}%
                </span>
              </div>
            </div>
            <div className="h-2 w-full overflow-hidden rounded-full bg-gray-100">
              <div
                className="h-full rounded-full transition-all duration-500"
                style={{
                  width: `${Math.min(d.rate, 100)}%`,
                  backgroundColor: d.color,
                }}
              />
            </div>
          </div>
        ))}
      </div>
      {!c && (
        <p className="mt-3 text-[10px] text-gray-400 italic">
          Select a county to see localized disparity estimates
        </p>
      )}
    </div>
  );
}
