// made by murari ambati
"use client";

import { useState, useCallback } from "react";
import {
  CountyMap,
  MetricKey,
  METRICS,
  type CountyEpiData,
} from "@/components/population/county-map";
import { DisparityChart } from "@/components/population/disparity-chart";
import { PopulationStats } from "@/components/population/population-stats";
import { CountyDetailPanel } from "@/components/population/county-detail-panel";
import { AIInsightsPanel } from "@/components/ai-insights-panel";

const METRIC_KEYS = Object.keys(METRICS) as MetricKey[];

export default function PopulationExplorerPage() {
  const [selectedMetric, setSelectedMetric] = useState<MetricKey>("mammographyRate");
  const [selectedCounty, setSelectedCounty] = useState<CountyEpiData | null>(null);

  const handleSelectCounty = useCallback(
    (county: CountyEpiData | null) => setSelectedCounty(county),
    [],
  );

  return (
    <div className="container mx-auto px-4 py-8">
      {/* Header */}
      <div className="mb-6">
        <h1 className="text-3xl font-bold text-gray-900">
          Population Explorer
        </h1>
        <p className="mt-2 text-gray-500 max-w-2xl">
          Interactive county-level choropleth of breast cancer screening and
          epidemiology across 3,200+ US counties. Click any county for an
          in-depth profile with demographics, risk factors, molecular subtypes,
          access metrics, and ScreenRoute policy projections.
        </p>
      </div>

      {/* Metric selector pills */}
      <div className="flex flex-wrap gap-2 mb-6">
        {METRIC_KEYS.map((key) => (
          <button
            key={key}
            onClick={() => setSelectedMetric(key)}
            className={`rounded-full px-4 py-1.5 text-xs font-medium transition-colors border ${
              selectedMetric === key
                ? "bg-blue-600 text-white border-blue-600"
                : "bg-white text-gray-600 border-gray-200 hover:border-blue-300 hover:text-blue-600"
            }`}
          >
            {METRICS[key].label}
          </button>
        ))}
      </div>

      {/* Map + sidebar */}
      <div className="grid gap-6 lg:grid-cols-3">
        <div className="lg:col-span-2 space-y-6">
          {/* Map card */}
          <div className="rounded-xl border bg-white shadow-sm p-4">
            <div className="flex items-center justify-between mb-3">
              <h2 className="text-lg font-semibold text-gray-800">
                {METRICS[selectedMetric].label} by County
              </h2>
              <span className="text-xs text-gray-400">
                Hover for quick stats &middot; Click to drill down
              </span>
            </div>
            <CountyMap
              selectedMetric={selectedMetric}
              onSelectCounty={handleSelectCounty}
              selectedFips={selectedCounty?.fips ?? null}
            />
          </div>

          {/* County detail (below map, full width) */}
          {selectedCounty && (
            <CountyDetailPanel
              county={selectedCounty}
              onClose={() => setSelectedCounty(null)}
            />
          )}
        </div>

        {/* Sidebar */}
        <div className="space-y-6">
          <PopulationStats selectedCounty={selectedCounty} />
          <DisparityChart selectedCounty={selectedCounty} />
        </div>
      </div>

      <div className="mt-6">
        <AIInsightsPanel
          feature="Population Epidemiology Explorer"
          prompt="Analyze breast cancer epidemiology across US populations at the county level. Cover: mammography screening rates by region, cancer incidence and mortality geographic variation, racial/ethnic disparities in screening access and outcomes, social determinants of health impact (poverty, insurance, rural vs urban), breast density prevalence patterns, and late-stage diagnosis geographic hotspots. Include data from SEER, BRFSS, and CDC screening statistics. Discuss strategies for reducing geographic disparities."
          title="AI Population Insights"
        />
      </div>
    </div>
  );
}
