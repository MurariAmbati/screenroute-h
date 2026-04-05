// made by murari ambati
"use client";

import { useEffect, useRef, useState, useMemo, useCallback } from "react";
import * as d3 from "d3";
import * as topojson from "topojson-client";

// ---------------------------------------------------------------------------
// County Epidemiology Data Simulator
// ---------------------------------------------------------------------------

export interface CountyEpiData {
  fips: string;
  name: string;
  state: string;
  stateAbbr: string;
  censusArea: number;
  population: number;
  medianAge: number;
  pctFemale: number;
  pctOver40: number;
  pctOver50: number;
  medianIncome: number;
  pctUninsured: number;
  pctRural: number;
  pctWhite: number;
  pctBlack: number;
  pctHispanic: number;
  pctAsian: number;
  pctNative: number;
  mammographyRate: number;
  mammographyRateAge4049: number;
  mammographyRateAge5074: number;
  cbtRate: number;
  mriSupplementalRate: number;
  bcIncidencePer100k: number;
  bcMortalityPer100k: number;
  bcSurvival5yr: number;
  earlyStageRate: number;
  lateStageRate: number;
  dcisRate: number;
  invasiveRate: number;
  erPositiveRate: number;
  herPositiveRate: number;
  tripleNegativeRate: number;
  avgGailRisk: number;
  avgTyrerCuzickRisk: number;
  highRiskPct: number;
  brca12Prevalence: number;
  avgBMI: number;
  hrtUseRate: number;
  facilitiesPer100k: number;
  radiologistsPer100k: number;
  avgTravelTimeMin: number;
  avgWaitDays: number;
  digitalMammoRate: number;
  tomoRate: number;
  recallRate: number;
  cdRate: number;
  ppv1: number;
  ppv2: number;
  biopsyRate: number;
  srDeltaSensitivity: number;
  srDeltaSpecificity: number;
  srDeltaCost: number;
  srDeltaCancersDetected: number;
  srDeltaOverdiagnosis: number;
  srProjectedQALYs: number;
}

// Seeded PRNG (mulberry32)
function mulberry32(seed: number) {
  return function () {
    seed |= 0;
    seed = (seed + 0x6d2b79f5) | 0;
    let t = Math.imul(seed ^ (seed >>> 15), 1 | seed);
    t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t;
    return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
  };
}

const STATE_ABBR: Record<string, string> = {
  "01": "AL", "02": "AK", "04": "AZ", "05": "AR", "06": "CA",
  "08": "CO", "09": "CT", "10": "DE", "11": "DC", "12": "FL",
  "13": "GA", "15": "HI", "16": "ID", "17": "IL", "18": "IN",
  "19": "IA", "20": "KS", "21": "KY", "22": "LA", "23": "ME",
  "24": "MD", "25": "MA", "26": "MI", "27": "MN", "28": "MS",
  "29": "MO", "30": "MT", "31": "NE", "32": "NV", "33": "NH",
  "34": "NJ", "35": "NM", "36": "NY", "37": "NC", "38": "ND",
  "39": "OH", "40": "OK", "41": "OR", "42": "PA", "44": "RI",
  "45": "SC", "46": "SD", "47": "TN", "48": "TX", "49": "UT",
  "50": "VT", "51": "VA", "53": "WA", "54": "WV", "55": "WI",
  "56": "WY",
};

const RURAL_STATES = new Set(["02", "16", "28", "30", "38", "46", "54", "56"]);
const HIGH_INCIDENCE_STATES = new Set(["09", "25", "33", "36", "42", "44", "10", "24"]);

export function simulateCountyData(
  fips: string,
  name: string,
  stateFips: string,
  censusArea: number,
): CountyEpiData {
  const seed = parseInt(fips.replace(/\D/g, ""), 10) || 1;
  const rng = mulberry32(seed);
  const r = () => rng();

  const isRural = RURAL_STATES.has(stateFips) || censusArea > 2000;
  const isHighIncidence = HIGH_INCIDENCE_STATES.has(stateFips);
  const stateAbbr = STATE_ABBR[stateFips] || stateFips;

  const popBase = Math.exp(8 + r() * 6);
  const population = Math.round(popBase * (isRural ? 0.3 : 1));
  const medianAge = 35 + r() * 15;
  const pctFemale = 0.49 + r() * 0.04;
  const pctOver40 = 0.35 + r() * 0.2;
  const pctOver50 = 0.22 + r() * 0.15;
  const medianIncome = Math.round(25000 + r() * 70000 * (isRural ? 0.6 : 1));
  const pctUninsured = isRural ? 0.08 + r() * 0.18 : 0.04 + r() * 0.12;
  const pctRural = isRural ? 0.4 + r() * 0.55 : r() * 0.3;

  const w = 0.4 + r() * 0.5;
  const b = 0.02 + r() * 0.35;
  const h = 0.02 + r() * 0.3;
  const a = r() * 0.12;
  const n = r() * 0.05;
  const total = w + b + h + a + n;

  const baseMammo = isRural ? 0.42 + r() * 0.25 : 0.55 + r() * 0.25;
  const mammographyRate = Math.min(0.92, baseMammo);
  const facilitiesPer100k = isRural ? r() * 2.5 : 1.5 + r() * 6;
  const radiologistsPer100k = isRural ? r() * 3 : 2 + r() * 8;
  const avgTravelTimeMin = isRural ? 25 + r() * 80 : 5 + r() * 25;
  const baseSEER = isHighIncidence ? 125 + r() * 25 : 100 + r() * 35;
  const bcIncidence = baseSEER + (r() - 0.5) * 20;
  const mortalityFactor = 0.12 + r() * 0.12 + (isRural ? 0.04 : 0) + (pctUninsured * 0.3);
  const bcMortality = bcIncidence * mortalityFactor;

  return {
    fips, name, state: stateAbbr, stateAbbr, censusArea, population,
    medianAge: Math.round(medianAge * 10) / 10,
    pctFemale: Math.round(pctFemale * 1000) / 1000,
    pctOver40: Math.round(pctOver40 * 1000) / 1000,
    pctOver50: Math.round(pctOver50 * 1000) / 1000,
    medianIncome,
    pctUninsured: Math.round(pctUninsured * 1000) / 1000,
    pctRural: Math.round(pctRural * 1000) / 1000,
    pctWhite: Math.round((w / total) * 1000) / 1000,
    pctBlack: Math.round((b / total) * 1000) / 1000,
    pctHispanic: Math.round((h / total) * 1000) / 1000,
    pctAsian: Math.round((a / total) * 1000) / 1000,
    pctNative: Math.round((n / total) * 1000) / 1000,
    mammographyRate: Math.round(mammographyRate * 1000) / 1000,
    mammographyRateAge4049: Math.round((mammographyRate * (0.7 + r() * 0.2)) * 1000) / 1000,
    mammographyRateAge5074: Math.round(Math.min(0.95, mammographyRate * (1.05 + r() * 0.1)) * 1000) / 1000,
    cbtRate: Math.round((0.3 + r() * 0.4) * 1000) / 1000,
    mriSupplementalRate: Math.round((r() * 0.08) * 10000) / 10000,
    bcIncidencePer100k: Math.round(bcIncidence * 10) / 10,
    bcMortalityPer100k: Math.round(bcMortality * 10) / 10,
    bcSurvival5yr: Math.round((0.82 + r() * 0.12 - (isRural ? 0.03 : 0)) * 1000) / 1000,
    earlyStageRate: Math.round((0.55 + r() * 0.2) * 1000) / 1000,
    lateStageRate: Math.round((0.2 + r() * 0.18) * 1000) / 1000,
    dcisRate: Math.round((0.18 + r() * 0.1) * 1000) / 1000,
    invasiveRate: Math.round((0.7 + r() * 0.12) * 1000) / 1000,
    erPositiveRate: Math.round((0.65 + r() * 0.15) * 1000) / 1000,
    herPositiveRate: Math.round((0.12 + r() * 0.1) * 1000) / 1000,
    tripleNegativeRate: Math.round((0.08 + r() * 0.12) * 1000) / 1000,
    avgGailRisk: Math.round((0.8 + r() * 1.5) * 100) / 100,
    avgTyrerCuzickRisk: Math.round((3 + r() * 8) * 10) / 10,
    highRiskPct: Math.round((0.05 + r() * 0.12) * 1000) / 1000,
    brca12Prevalence: Math.round((0.002 + r() * 0.008) * 10000) / 10000,
    avgBMI: Math.round((24 + r() * 8) * 10) / 10,
    hrtUseRate: Math.round((0.02 + r() * 0.08) * 1000) / 1000,
    facilitiesPer100k: Math.round(facilitiesPer100k * 10) / 10,
    radiologistsPer100k: Math.round(radiologistsPer100k * 10) / 10,
    avgTravelTimeMin: Math.round(avgTravelTimeMin),
    avgWaitDays: Math.round(3 + r() * 25),
    digitalMammoRate: Math.round((0.7 + r() * 0.28) * 1000) / 1000,
    tomoRate: Math.round((0.2 + r() * 0.6) * 1000) / 1000,
    recallRate: Math.round((0.06 + r() * 0.1) * 1000) / 1000,
    cdRate: Math.round((3 + r() * 6) * 10) / 10,
    ppv1: Math.round((0.03 + r() * 0.07) * 1000) / 1000,
    ppv2: Math.round((0.15 + r() * 0.2) * 1000) / 1000,
    biopsyRate: Math.round((0.01 + r() * 0.03) * 1000) / 1000,
    srDeltaSensitivity: Math.round((0.02 + r() * 0.08) * 1000) / 1000,
    srDeltaSpecificity: Math.round((0.01 + r() * 0.05) * 1000) / 1000,
    srDeltaCost: Math.round((-0.25 + r() * 0.15) * 1000) / 1000,
    srDeltaCancersDetected: Math.round(r() * 5 * 10) / 10,
    srDeltaOverdiagnosis: Math.round((-0.05 - r() * 0.1) * 1000) / 1000,
    srProjectedQALYs: Math.round((r() * 3 + 0.2) * 100) / 100,
  };
}

// ---------------------------------------------------------------------------
// Metric configurations
// ---------------------------------------------------------------------------

export type MetricKey =
  | "mammographyRate"
  | "bcIncidencePer100k"
  | "bcMortalityPer100k"
  | "lateStageRate"
  | "pctUninsured"
  | "avgTravelTimeMin"
  | "facilitiesPer100k"
  | "medianIncome"
  | "tripleNegativeRate"
  | "recallRate";

export const METRICS: Record<
  MetricKey,
  {
    label: string;
    format: (v: number) => string;
    domain: [number, number];
    invertColor?: boolean;
  }
> = {
  mammographyRate: {
    label: "Mammography Rate",
    format: (v) => `${(v * 100).toFixed(1)}%`,
    domain: [0.3, 0.9],
  },
  bcIncidencePer100k: {
    label: "BC Incidence (per 100k)",
    format: (v) => v.toFixed(1),
    domain: [80, 160],
    invertColor: true,
  },
  bcMortalityPer100k: {
    label: "BC Mortality (per 100k)",
    format: (v) => v.toFixed(1),
    domain: [10, 35],
    invertColor: true,
  },
  lateStageRate: {
    label: "Late-Stage Diagnosis",
    format: (v) => `${(v * 100).toFixed(1)}%`,
    domain: [0.15, 0.45],
    invertColor: true,
  },
  pctUninsured: {
    label: "Uninsured Rate",
    format: (v) => `${(v * 100).toFixed(1)}%`,
    domain: [0.02, 0.25],
    invertColor: true,
  },
  avgTravelTimeMin: {
    label: "Avg Travel Time",
    format: (v) => `${Math.round(v)} min`,
    domain: [5, 100],
    invertColor: true,
  },
  facilitiesPer100k: {
    label: "Facilities (per 100k)",
    format: (v) => v.toFixed(1),
    domain: [0, 8],
  },
  medianIncome: {
    label: "Median Household Income",
    format: (v) => `$${(v / 1000).toFixed(0)}k`,
    domain: [20000, 100000],
  },
  tripleNegativeRate: {
    label: "Triple-Negative Rate",
    format: (v) => `${(v * 100).toFixed(1)}%`,
    domain: [0.05, 0.2],
    invertColor: true,
  },
  recallRate: {
    label: "Recall Rate",
    format: (v) => `${(v * 100).toFixed(1)}%`,
    domain: [0.05, 0.16],
    invertColor: true,
  },
};

// ---------------------------------------------------------------------------
// TopoJSON URL (US Atlas — ~700KB, loads fast)
// ---------------------------------------------------------------------------
const TOPOJSON_URL =
  "https://cdn.jsdelivr.net/npm/us-atlas@3/counties-10m.json";

// ---------------------------------------------------------------------------
// Canvas-based County Map (performant for 3,200+ shapes)
// ---------------------------------------------------------------------------

export function CountyMap({
  selectedMetric = "mammographyRate",
  onSelectCounty,
  selectedFips,
}: {
  selectedMetric?: MetricKey;
  onSelectCounty?: (data: CountyEpiData | null) => void;
  selectedFips?: string | null;
}) {
  const containerRef = useRef<HTMLDivElement>(null);
  const canvasRef = useRef<HTMLCanvasElement>(null);
  const tooltipRef = useRef<HTMLDivElement>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [mounted, setMounted] = useState(false);

  const geoRef = useRef<{
    counties: any;
    stateMesh: any;
    nationMesh: any;
  } | null>(null);
  const countyDataRef = useRef<Map<string, CountyEpiData>>(new Map());
  const projectionRef = useRef<d3.GeoProjection | null>(null);

  const metricConfig = METRICS[selectedMetric];

  const colorScale = useMemo(() => {
    const [lo, hi] = metricConfig.domain;
    if (metricConfig.invertColor) {
      return d3.scaleSequential(d3.interpolateRdYlGn).domain([hi, lo]);
    }
    return d3.scaleSequential(d3.interpolateRdYlGn).domain([lo, hi]);
  }, [selectedMetric, metricConfig]);

  useEffect(() => {
    setMounted(true);
  }, []);

  // Fetch TopoJSON once
  useEffect(() => {
    let cancelled = false;

    async function load() {
      try {
        setLoading(true);
        setError(null);

        const res = await fetch(TOPOJSON_URL);
        if (!res.ok) throw new Error(`Fetch failed: ${res.status}`);
        const topo = await res.json();
        if (cancelled) return;

        // Convert TopoJSON to GeoJSON
        const counties = topojson.feature(topo, topo.objects.counties) as any;
        const stateMesh = topojson.mesh(
          topo,
          topo.objects.states,
          (a: any, b: any) => a !== b,
        );
        const nationMesh = topojson.mesh(topo, topo.objects.nation);

        geoRef.current = { counties, stateMesh, nationMesh };

        // Simulate epidemiology data for each county
        const dataMap = new Map<string, CountyEpiData>();
        for (const feature of counties.features) {
          const fips = String(feature.id).padStart(5, "0");
          const stateFips = fips.slice(0, 2);
          // Skip territories not in our state lookup
          if (!STATE_ABBR[stateFips]) continue;
          const rng = mulberry32(parseInt(fips, 10));
          const countyArea = 100 + rng() * 5000;
          const countyName = feature.properties?.name || `County ${fips}`;
          const data = simulateCountyData(fips, countyName, stateFips, countyArea);
          dataMap.set(fips, data);
        }
        countyDataRef.current = dataMap;
        setLoading(false);
      } catch (err: any) {
        if (!cancelled) {
          setError(err.message);
          setLoading(false);
        }
      }
    }

    load();
    return () => {
      cancelled = true;
    };
  }, []);

  // Canvas render
  const renderCanvas = useCallback(() => {
    const canvas = canvasRef.current;
    const container = containerRef.current;
    const geo = geoRef.current;
    if (!canvas || !container || !geo) return;

    const dpr = window.devicePixelRatio || 1;
    const width = container.clientWidth;
    if (width === 0) return; // container not laid out yet
    const height = Math.min(550, Math.round(width * 0.58));

    canvas.width = width * dpr;
    canvas.height = height * dpr;
    canvas.style.width = `${width}px`;
    canvas.style.height = `${height}px`;

    const ctx = canvas.getContext("2d");
    if (!ctx) return;
    ctx.setTransform(dpr, 0, 0, dpr, 0, 0);

    const projection = d3.geoAlbersUsa().fitSize([width, height], geo.counties);
    projectionRef.current = projection;
    const path = d3.geoPath(projection, ctx);

    // Clear
    ctx.clearRect(0, 0, width, height);

    // Draw each county fill
    for (const feature of geo.counties.features) {
      const fips = String(feature.id).padStart(5, "0");
      const county = countyDataRef.current.get(fips);
      ctx.beginPath();
      path(feature);
      if (county) {
        const val = (county as any)[selectedMetric];
        ctx.fillStyle = colorScale(val) || "#e2e8f0";
      } else {
        ctx.fillStyle = "#f1f5f9";
      }
      ctx.fill();
    }

    // County borders (thin)
    ctx.beginPath();
    path(geo.counties);
    ctx.strokeStyle = "rgba(148, 163, 184, 0.25)";
    ctx.lineWidth = 0.25;
    ctx.stroke();

    // State borders
    ctx.beginPath();
    path(geo.stateMesh);
    ctx.strokeStyle = "rgba(71, 85, 105, 0.5)";
    ctx.lineWidth = 1;
    ctx.stroke();

    // Nation border
    ctx.beginPath();
    path(geo.nationMesh);
    ctx.strokeStyle = "rgba(30, 41, 59, 0.7)";
    ctx.lineWidth = 1.5;
    ctx.stroke();

    // Highlight selected county
    if (selectedFips) {
      const feature = geo.counties.features.find(
        (f: any) => String(f.id).padStart(5, "0") === selectedFips,
      );
      if (feature) {
        ctx.beginPath();
        path(feature);
        ctx.strokeStyle = "#1d4ed8";
        ctx.lineWidth = 2.5;
        ctx.stroke();
      }
    }
  }, [selectedMetric, selectedFips, colorScale]);

  // Render when data loads or metric/selection changes
  useEffect(() => {
    if (!loading && geoRef.current && mounted) {
      renderCanvas();
    }
  }, [loading, mounted, renderCanvas]);

  // Resize handler
  useEffect(() => {
    if (loading || !mounted) return;
    const onResize = () => renderCanvas();
    window.addEventListener("resize", onResize);
    return () => window.removeEventListener("resize", onResize);
  }, [loading, mounted, renderCanvas]);

  // Find county under cursor
  const findCountyAtPoint = useCallback(
    (clientX: number, clientY: number): CountyEpiData | null => {
      const canvas = canvasRef.current;
      const geo = geoRef.current;
      const projection = projectionRef.current;
      if (!canvas || !geo || !projection) return null;

      const rect = canvas.getBoundingClientRect();
      const x = clientX - rect.left;
      const y = clientY - rect.top;

      const coords = projection.invert?.([x, y]);
      if (!coords) return null;

      for (const feature of geo.counties.features) {
        if (d3.geoContains(feature, coords)) {
          const fips = String(feature.id).padStart(5, "0");
          return countyDataRef.current.get(fips) || null;
        }
      }
      return null;
    },
    [],
  );

  const handleMouseMove = useCallback(
    (e: React.MouseEvent<HTMLCanvasElement>) => {
      const tooltip = tooltipRef.current;
      if (!tooltip) return;

      const county = findCountyAtPoint(e.clientX, e.clientY);
      if (county) {
        const val = (county as any)[selectedMetric];
        tooltip.innerHTML = `
          <div class="font-semibold text-gray-900">${county.name}, ${county.stateAbbr}</div>
          <div class="text-xs text-gray-500">${metricConfig.label}: <strong>${metricConfig.format(val)}</strong></div>
          <div class="text-xs text-gray-500">Pop: ${county.population.toLocaleString()}</div>
          <div class="text-[10px] text-gray-400 mt-0.5">Click for details</div>
        `;
        tooltip.style.display = "block";
        const rect = canvasRef.current!.getBoundingClientRect();
        tooltip.style.left = `${e.clientX - rect.left + 14}px`;
        tooltip.style.top = `${e.clientY - rect.top - 10}px`;
      } else {
        tooltip.style.display = "none";
      }
    },
    [findCountyAtPoint, selectedMetric, metricConfig],
  );

  const handleClick = useCallback(
    (e: React.MouseEvent<HTMLCanvasElement>) => {
      const county = findCountyAtPoint(e.clientX, e.clientY);
      if (onSelectCounty) {
        if (county && county.fips === selectedFips) {
          onSelectCounty(null);
        } else {
          onSelectCounty(county);
        }
      }
    },
    [findCountyAtPoint, onSelectCounty, selectedFips],
  );

  const handleMouseLeave = useCallback(() => {
    const tooltip = tooltipRef.current;
    if (tooltip) tooltip.style.display = "none";
  }, []);

  // ── Render states ─────────────────────────────────────────────

  if (error) {
    return (
      <div className="flex h-[500px] items-center justify-center rounded-lg border bg-red-50 text-red-600">
        <div className="text-center">
          <p className="font-medium">Failed to load map data</p>
          <p className="text-sm mt-1">{error}</p>
        </div>
      </div>
    );
  }

  if (loading || !mounted) {
    return (
      <div className="flex h-[500px] items-center justify-center rounded-lg border bg-gray-50">
        <div className="text-center">
          <div className="h-8 w-8 mx-auto animate-spin rounded-full border-4 border-blue-500 border-t-transparent" />
          <p className="mt-3 text-sm text-gray-500">
            Loading 3,200+ US counties...
          </p>
          <p className="text-xs text-gray-400 mt-1">
            Fetching topology and simulating epidemiology data
          </p>
        </div>
      </div>
    );
  }

  return (
    <div ref={containerRef} className="relative">
      <canvas
        ref={canvasRef}
        className="w-full cursor-crosshair rounded"
        onMouseMove={handleMouseMove}
        onClick={handleClick}
        onMouseLeave={handleMouseLeave}
      />
      {/* Tooltip */}
      <div
        ref={tooltipRef}
        className="absolute pointer-events-none z-50 rounded-lg bg-white shadow-lg border px-3 py-2 text-sm"
        style={{ display: "none" }}
      />
      {/* Legend */}
      <div className="flex items-center justify-between mt-2 px-1">
        <span className="text-xs text-gray-400">
          {metricConfig.format(metricConfig.domain[0])}
        </span>
        <div
          className="flex-1 mx-2 h-2.5 rounded-full overflow-hidden"
          style={{
            background: `linear-gradient(to right, ${Array.from(
              { length: 11 },
              (_, i) => {
                const t = i / 10;
                const [lo, hi] = metricConfig.domain;
                return colorScale(lo + t * (hi - lo));
              },
            ).join(", ")})`,
          }}
        />
        <span className="text-xs text-gray-400">
          {metricConfig.format(metricConfig.domain[1])}
        </span>
      </div>
      <p className="text-center text-[10px] text-gray-400 mt-0.5">
        {metricConfig.label}
      </p>
    </div>
  );
}
