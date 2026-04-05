// made by murari ambati
"use client";

import { useState, useRef, useEffect, useCallback, useMemo } from "react";
import { AIInsightsPanel } from "@/components/ai-insights-panel";

/* ─── Patient Profiles (user-selectable) ─── */
interface PatientProfile {
  id: string;
  name: string;
  age: number;
  breastDensity: "A" | "B" | "C" | "D";
  menopausal: "pre" | "peri" | "post";
  bpe: "minimal" | "mild" | "moderate" | "marked";
  breastVolumeCc: number;
  fgtPercentage: number;
  vesselDensity: number;
  hormoneStatus: string;
  geneticRisk: string;
  priorBiopsies: number;
}

const PATIENTS: PatientProfile[] = [
  { id: "P001", name: "Patient A — Low Risk", age: 52, breastDensity: "A", menopausal: "post", bpe: "minimal", breastVolumeCc: 820, fgtPercentage: 8.2, vesselDensity: 0.12, hormoneStatus: "ER+/PR+/HER2−", geneticRisk: "Average (no pathogenic variants)", priorBiopsies: 0 },
  { id: "P002", name: "Patient B — Moderate Risk", age: 44, breastDensity: "C", menopausal: "pre", bpe: "moderate", breastVolumeCc: 650, fgtPercentage: 42.7, vesselDensity: 0.38, hormoneStatus: "ER+/PR−/HER2−", geneticRisk: "CHEK2 c.1100delC carrier", priorBiopsies: 1 },
  { id: "P003", name: "Patient C — High Risk", age: 38, breastDensity: "D", menopausal: "pre", bpe: "marked", breastVolumeCc: 540, fgtPercentage: 71.3, vesselDensity: 0.62, hormoneStatus: "Triple Negative", geneticRisk: "BRCA1 185delAG carrier", priorBiopsies: 3 },
  { id: "P004", name: "Patient D — Post-Treatment", age: 61, breastDensity: "B", menopausal: "post", bpe: "mild", breastVolumeCc: 780, fgtPercentage: 22.1, vesselDensity: 0.25, hormoneStatus: "ER+/PR+/HER2+", geneticRisk: "ATM c.7271T>G heterozygous", priorBiopsies: 2 },
];

/* ─── Segmentation layer config ─── */
interface LayerConfig {
  id: string;
  label: string;
  color: string;
  alpha: number;
  visible: boolean;
  description: string;
}

/* ─── Seeded random for deterministic patient-based rendering ─── */
function seededRandom(seed: number) {
  let s = seed;
  return () => {
    s = (s * 16807 + 0) % 2147483647;
    return (s - 1) / 2147483646;
  };
}

/* ─── Main Component ─── */
export default function BreastModelViewer() {
  const canvasRef = useRef<HTMLCanvasElement>(null);
  const [selectedPatientIdx, setSelectedPatientIdx] = useState(1);
  const patient = PATIENTS[selectedPatientIdx];

  const [selectedSlice, setSelectedSlice] = useState(64);
  const totalSlices = 128;
  const [viewPlane, setViewPlane] = useState<"axial" | "sagittal" | "coronal">("axial");
  const [viewport, setViewport] = useState({ x: 0, y: 0, zoom: 1 });

  /* Layer toggles */
  const [layers, setLayers] = useState<LayerConfig[]>([
    { id: "breast", label: "Breast Tissue", color: "#c8aa8c", alpha: 0.5, visible: true, description: "Stage 1 U-Net: whole breast segmentation mask from DCE-MRI" },
    { id: "fgt", label: "Fibroglandular Tissue (FGT)", color: "#6366f1", alpha: 0.6, visible: true, description: "Stage 2 U-Net: FGT segmentation — correlates with density & cancer risk" },
    { id: "vessels", label: "Blood Vessels", color: "#ef4444", alpha: 0.7, visible: true, description: "Stage 2 U-Net: vascular network — elevated vascularity linked to angiogenesis" },
    { id: "fat", label: "Adipose Tissue", color: "#fbbf24", alpha: 0.3, visible: false, description: "Inverse of FGT mask — fatty tissue zones" },
    { id: "lesion", label: "Suspicious Regions", color: "#f97316", alpha: 0.8, visible: true, description: "AI-flagged regions of interest based on enhancement kinetics" },
  ]);

  const [windowLevel, setWindowLevel] = useState({ width: 400, center: 60 });
  const [showMetrics, setShowMetrics] = useState(true);
  const [segStage, setSegStage] = useState<1 | 2>(2);

  /* Segmentation quality metrics — vary by patient profile */
  const segMetrics = useMemo(() => {
    const densityFactor = { A: 0, B: 1, C: 2, D: 3 }[patient.breastDensity];
    const baseDice = 0.94 - densityFactor * 0.03;
    return {
      breastDice: Math.min(0.98, baseDice + 0.02),
      fgtDice: baseDice - 0.05,
      vesselDice: baseDice - 0.12,
      breastHD95: 2.1 + densityFactor * 0.8,
      fgtHD95: 3.4 + densityFactor * 1.2,
      vesselHD95: 4.8 + densityFactor * 1.5,
      breastSens: 0.96 - densityFactor * 0.02,
      fgtSens: 0.91 - densityFactor * 0.04,
      vesselSens: 0.84 - densityFactor * 0.05,
      breastSpec: 0.99 - densityFactor * 0.01,
      fgtSpec: 0.97 - densityFactor * 0.02,
      vesselSpec: 0.95 - densityFactor * 0.03,
      fgtVolumeCc: patient.breastVolumeCc * (patient.fgtPercentage / 100),
      vesselVolumeCc: patient.breastVolumeCc * patient.vesselDensity * 0.08,
      bpe: patient.bpe,
    };
  }, [patient]);

  const toggleLayer = (id: string) => {
    setLayers(prev => prev.map(l => l.id === id ? { ...l, visible: !l.visible } : l));
  };

  const setLayerAlpha = (id: string, alpha: number) => {
    setLayers(prev => prev.map(l => l.id === id ? { ...l, alpha } : l));
  };

  /* ─── Canvas Renderer ─── */
  const renderCanvas = useCallback(() => {
    const canvas = canvasRef.current;
    if (!canvas) return;
    const ctx = canvas.getContext("2d");
    if (!ctx) return;
    const { width, height } = canvas;
    ctx.clearRect(0, 0, width, height);
    ctx.fillStyle = "#0a0a0f";
    ctx.fillRect(0, 0, width, height);

    const rng = seededRandom(patient.id.charCodeAt(3) * 1000 + selectedSlice * 7 + (viewPlane === "axial" ? 0 : viewPlane === "sagittal" ? 1000 : 2000));

    ctx.save();
    ctx.translate(width / 2 + viewport.x, height / 2 + viewport.y);
    ctx.scale(viewport.zoom, viewport.zoom);

    const radius = Math.min(width, height) * 0.38;
    const densityFac = { A: 0.1, B: 0.3, C: 0.55, D: 0.8 }[patient.breastDensity];
    const sliceNorm = selectedSlice / totalSlices;
    const sliceRadiusFactor = 1 - Math.pow((sliceNorm - 0.5) * 2, 2) * 0.4;

    /* Breast tissue (Stage 1 output) */
    const breastLayer = layers.find(l => l.id === "breast")!;
    if (breastLayer.visible) {
      ctx.beginPath();
      const rX = radius * sliceRadiusFactor;
      const rY = radius * 0.82 * sliceRadiusFactor;
      ctx.ellipse(0, 0, rX, rY, 0, 0, Math.PI * 2);
      const breastGrad = ctx.createRadialGradient(0, 0, 0, 0, 0, rX);
      breastGrad.addColorStop(0, `rgba(200, 170, 140, ${breastLayer.alpha * 0.8})`);
      breastGrad.addColorStop(1, `rgba(160, 130, 100, ${breastLayer.alpha * 0.4})`);
      ctx.fillStyle = breastGrad;
      ctx.fill();
      ctx.strokeStyle = `rgba(255,255,255,0.25)`;
      ctx.lineWidth = 1.5;
      ctx.stroke();
    }

    /* Adipose tissue */
    const fatLayer = layers.find(l => l.id === "fat")!;
    if (fatLayer.visible) {
      const fatCount = 6 + Math.floor(rng() * 4);
      for (let i = 0; i < fatCount; i++) {
        const angle = rng() * Math.PI * 2;
        const dist = rng() * radius * 0.6 * sliceRadiusFactor;
        const fx = Math.cos(angle) * dist;
        const fy = Math.sin(angle) * dist * 0.82;
        const fr = radius * (0.06 + rng() * 0.08) * (1 - densityFac);
        if (fr > 2) {
          ctx.beginPath();
          ctx.ellipse(fx, fy, fr, fr * (0.7 + rng() * 0.3), rng() * Math.PI, 0, Math.PI * 2);
          ctx.fillStyle = `rgba(251, 191, 36, ${fatLayer.alpha * 0.4})`;
          ctx.fill();
        }
      }
    }

    /* FGT — fibroglandular tissue (Stage 2 output) */
    const fgtLayer = layers.find(l => l.id === "fgt")!;
    if (fgtLayer.visible) {
      const fgtRegions = Math.floor(4 + densityFac * 12);
      for (let i = 0; i < fgtRegions; i++) {
        const angle = rng() * Math.PI * 2;
        const maxDist = radius * 0.65 * sliceRadiusFactor;
        const dist = (0.1 + rng() * 0.85) * maxDist;
        const fx = Math.cos(angle) * dist;
        const fy = Math.sin(angle) * dist * 0.82;
        const fgtSize = radius * (0.03 + densityFac * 0.08 + rng() * 0.05);

        ctx.beginPath();
        ctx.ellipse(fx, fy, fgtSize, fgtSize * (0.6 + rng() * 0.4), rng() * Math.PI, 0, Math.PI * 2);
        const fgtGrad = ctx.createRadialGradient(fx, fy, 0, fx, fy, fgtSize);
        fgtGrad.addColorStop(0, `rgba(99, 102, 241, ${fgtLayer.alpha * 0.7})`);
        fgtGrad.addColorStop(1, `rgba(99, 102, 241, ${fgtLayer.alpha * 0.15})`);
        ctx.fillStyle = fgtGrad;
        ctx.fill();
      }

      /* Ductal tree structures */
      ctx.strokeStyle = `rgba(129, 140, 248, ${fgtLayer.alpha * 0.5})`;
      ctx.lineWidth = 1.2;
      for (let i = 0; i < 5 + Math.floor(densityFac * 6); i++) {
        const startAngle = (i / (5 + densityFac * 6)) * Math.PI * 2;
        ctx.beginPath();
        ctx.moveTo(0, 0);
        let cx = 0, cy = 0;
        const segments = 4 + Math.floor(rng() * 3);
        for (let s = 0; s < segments; s++) {
          const len = radius * (0.08 + rng() * 0.12) * sliceRadiusFactor;
          const ang = startAngle + (rng() - 0.5) * 0.8;
          cx += Math.cos(ang) * len;
          cy += Math.sin(ang) * len * 0.82;
          ctx.lineTo(cx, cy);
        }
        ctx.stroke();
      }
    }

    /* Blood vessels (Stage 2 output) */
    const vesselLayer = layers.find(l => l.id === "vessels")!;
    if (vesselLayer.visible) {
      const vesselCount = Math.floor(3 + patient.vesselDensity * 20);
      ctx.lineCap = "round";
      for (let v = 0; v < vesselCount; v++) {
        const startAngle = rng() * Math.PI * 2;
        const startDist = rng() * radius * 0.3 * sliceRadiusFactor;
        let vx = Math.cos(startAngle) * startDist;
        let vy = Math.sin(startAngle) * startDist * 0.82;
        const thickness = 0.8 + rng() * 2.5;

        ctx.beginPath();
        ctx.moveTo(vx, vy);
        ctx.strokeStyle = `rgba(239, 68, 68, ${vesselLayer.alpha * (0.5 + rng() * 0.5)})`;
        ctx.lineWidth = thickness;

        const segs = 5 + Math.floor(rng() * 8);
        for (let s = 0; s < segs; s++) {
          const segLen = radius * (0.03 + rng() * 0.06) * sliceRadiusFactor;
          const ang = startAngle + (rng() - 0.5) * 1.5;
          vx += Math.cos(ang) * segLen;
          vy += Math.sin(ang) * segLen * 0.82;
          ctx.lineTo(vx, vy);
        }
        ctx.stroke();

        /* Branch points */
        if (rng() > 0.5) {
          ctx.beginPath();
          ctx.arc(vx, vy, thickness * 0.8, 0, Math.PI * 2);
          ctx.fillStyle = `rgba(252, 165, 165, ${vesselLayer.alpha * 0.6})`;
          ctx.fill();
        }
      }
    }

    /* Suspicious lesion regions */
    const lesionLayer = layers.find(l => l.id === "lesion")!;
    if (lesionLayer.visible && patient.priorBiopsies > 0) {
      const lesionCount = Math.min(patient.priorBiopsies, 3);
      for (let i = 0; i < lesionCount; i++) {
        const la = rng() * Math.PI * 2;
        const ld = radius * (0.15 + rng() * 0.35) * sliceRadiusFactor;
        const lx = Math.cos(la) * ld;
        const ly = Math.sin(la) * ld * 0.82;
        const lr = radius * (0.04 + rng() * 0.05);

        /* Spiculated outline */
        ctx.beginPath();
        const spikes = 12 + Math.floor(rng() * 8);
        for (let s = 0; s <= spikes; s++) {
          const a = (s / spikes) * Math.PI * 2;
          const spike = s % 2 === 0 ? lr * (1.2 + rng() * 0.4) : lr * (0.7 + rng() * 0.2);
          const sx = lx + Math.cos(a) * spike;
          const sy = ly + Math.sin(a) * spike;
          if (s === 0) ctx.moveTo(sx, sy); else ctx.lineTo(sx, sy);
        }
        ctx.closePath();
        const lesGrad = ctx.createRadialGradient(lx, ly, 0, lx, ly, lr * 1.5);
        lesGrad.addColorStop(0, `rgba(249, 115, 22, ${lesionLayer.alpha * 0.7})`);
        lesGrad.addColorStop(1, `rgba(249, 115, 22, ${lesionLayer.alpha * 0.1})`);
        ctx.fillStyle = lesGrad;
        ctx.fill();
        ctx.strokeStyle = `rgba(249, 115, 22, ${lesionLayer.alpha})`;
        ctx.lineWidth = 1.5;
        ctx.stroke();

        ctx.fillStyle = "#fff";
        ctx.font = "10px Inter, sans-serif";
        ctx.fillText(`ROI-${i + 1}`, lx + lr + 4, ly + 3);
      }
    }

    ctx.restore();

    /* HUD overlay */
    ctx.fillStyle = "rgba(255,255,255,0.75)";
    ctx.font = "11px monospace";
    ctx.fillText(`${viewPlane.toUpperCase()} | Slice ${selectedSlice}/${totalSlices}`, 10, 18);
    ctx.fillText(`Patient: ${patient.id} | Density: BI-RADS ${patient.breastDensity}`, 10, 33);
    ctx.fillText(`FGT: ${patient.fgtPercentage}% | Vascularity: ${(patient.vesselDensity * 100).toFixed(0)}%`, 10, 48);
    ctx.fillText(`Stage ${segStage}/2 U-Net | W:${windowLevel.width} L:${windowLevel.center}`, 10, 63);
    ctx.fillText(`Zoom: ${(viewport.zoom * 100).toFixed(0)}%`, 10, 78);

    /* Scale bar */
    const scaleLen = 50 * viewport.zoom;
    ctx.strokeStyle = "#fff";
    ctx.lineWidth = 2;
    ctx.beginPath();
    ctx.moveTo(width - 20 - scaleLen, height - 20);
    ctx.lineTo(width - 20, height - 20);
    ctx.stroke();
    ctx.fillStyle = "#fff";
    ctx.font = "10px monospace";
    ctx.fillText(`${Math.round(50 / viewport.zoom)}mm`, width - 20 - scaleLen, height - 8);
  }, [patient, selectedSlice, viewPlane, viewport, layers, windowLevel, segStage]);

  useEffect(() => { renderCanvas(); }, [renderCanvas]);

  useEffect(() => {
    const canvas = canvasRef.current;
    if (!canvas) return;
    const resize = () => {
      const parent = canvas.parentElement;
      if (parent) {
        canvas.width = parent.clientWidth;
        canvas.height = parent.clientHeight;
        renderCanvas();
      }
    };
    resize();
    window.addEventListener("resize", resize);
    return () => window.removeEventListener("resize", resize);
  }, [renderCanvas]);

  const handleWheel = (e: React.WheelEvent) => {
    e.preventDefault();
    setViewport(v => ({ ...v, zoom: Math.max(0.2, Math.min(5, v.zoom * (e.deltaY > 0 ? 0.92 : 1.08))) }));
  };

  const densityLabel = { A: "Almost entirely fatty", B: "Scattered fibroglandular", C: "Heterogeneously dense", D: "Extremely dense" };
  const bpeLabel = { minimal: "Minimal", mild: "Mild", moderate: "Moderate", marked: "Marked" };

  return (
    <div className="flex flex-col h-screen bg-gray-50">
      {/* Top toolbar */}
      <div className="flex items-center gap-3 px-3 py-2 bg-white border-b border-gray-200 flex-wrap">
        <h2 className="text-sm font-bold text-blue-600 mr-2">3D Breast FGT & Vessel Segmentation Viewer</h2>
        <span className="text-[10px] px-2 py-0.5 bg-indigo-100 text-indigo-600 rounded-full">Mazurowski Lab Pipeline</span>

        <select
          value={selectedPatientIdx}
          onChange={e => { setSelectedPatientIdx(Number(e.target.value)); setSelectedSlice(64); }}
          className="text-xs bg-gray-50 border border-gray-200 rounded px-2 py-1"
        >
          {PATIENTS.map((p, i) => (
            <option key={p.id} value={i}>{p.name}</option>
          ))}
        </select>

        <div className="flex gap-1">
          {(["axial", "sagittal", "coronal"] as const).map(p => (
            <button key={p} onClick={() => setViewPlane(p)}
              className={`px-2 py-1 text-xs rounded ${viewPlane === p ? "bg-blue-600" : "bg-gray-100 hover:bg-gray-200"}`}>
              {p.charAt(0).toUpperCase() + p.slice(1)}
            </button>
          ))}
        </div>

        <div className="flex gap-1 items-center">
          <span className="text-[10px] text-gray-500">Stage:</span>
          {([1, 2] as const).map(s => (
            <button key={s} onClick={() => setSegStage(s)}
              className={`px-2 py-1 text-xs rounded ${segStage === s ? "bg-purple-600" : "bg-gray-100 hover:bg-gray-200"}`}>
              {s === 1 ? "1 — Breast" : "2 — FGT+Vessels"}
            </button>
          ))}
        </div>

        <button onClick={() => setViewport({ x: 0, y: 0, zoom: 1 })}
          className="px-2 py-1 text-xs bg-gray-100 hover:bg-gray-200 rounded ml-auto">
          Reset View
        </button>
      </div>

      <div className="flex flex-1 overflow-hidden">
        {/* Canvas */}
        <div className="flex-1 relative">
          <canvas ref={canvasRef} onWheel={handleWheel} className="w-full h-full cursor-crosshair" />
          <div className="absolute right-3 top-3 bottom-3 flex flex-col items-center">
            <span className="text-[10px] text-gray-500 mb-1">{totalSlices}</span>
            <input type="range" min={1} max={totalSlices} value={selectedSlice}
              onChange={e => setSelectedSlice(Number(e.target.value))}
              style={{ writingMode: "vertical-lr", direction: "rtl" }} className="flex-1" />
            <span className="text-[10px] text-gray-500 mt-1">1</span>
          </div>
        </div>

        {/* Right panel */}
        <div className="w-80 bg-white border-l border-gray-200 overflow-y-auto">
          {/* Patient info */}
          <div className="p-3 border-b border-gray-200">
            <h3 className="text-xs font-bold text-gray-600 uppercase mb-2">Patient Profile</h3>
            <div className="grid grid-cols-2 gap-x-3 gap-y-1 text-xs">
              <span className="text-gray-500">ID</span><span>{patient.id}</span>
              <span className="text-gray-500">Age</span><span>{patient.age}y</span>
              <span className="text-gray-500">ACR Density</span>
              <span className={`font-semibold ${patient.breastDensity >= "C" ? "text-orange-600" : "text-green-600"}`}>
                {patient.breastDensity} — {densityLabel[patient.breastDensity]}
              </span>
              <span className="text-gray-500">Menopausal</span><span className="capitalize">{patient.menopausal}-menopausal</span>
              <span className="text-gray-500">BPE</span><span>{bpeLabel[patient.bpe]}</span>
              <span className="text-gray-500">Breast Vol</span><span>{patient.breastVolumeCc} cc</span>
              <span className="text-gray-500">FGT %</span>
              <span className={`font-semibold ${patient.fgtPercentage > 50 ? "text-red-600" : patient.fgtPercentage > 25 ? "text-yellow-600" : "text-green-600"}`}>
                {patient.fgtPercentage}%
              </span>
              <span className="text-gray-500">Vascularity</span>
              <span className={`font-semibold ${patient.vesselDensity > 0.4 ? "text-red-600" : "text-yellow-600"}`}>
                {(patient.vesselDensity * 100).toFixed(0)}%
              </span>
              <span className="text-gray-500">Receptor</span><span className="text-[10px]">{patient.hormoneStatus}</span>
              <span className="text-gray-500">Genetic</span><span className="text-[10px]">{patient.geneticRisk}</span>
              <span className="text-gray-500">Prior Biopsies</span><span>{patient.priorBiopsies}</span>
            </div>
          </div>

          {/* Segmentation layers */}
          <div className="p-3 border-b border-gray-200">
            <h3 className="text-xs font-bold text-gray-600 uppercase mb-2">Segmentation Layers</h3>
            <div className="space-y-2">
              {layers.map(layer => (
                <div key={layer.id} className={`p-2 rounded border ${layer.visible ? "border-gray-300 bg-gray-100" : "border-gray-200 bg-gray-50 opacity-50"}`}>
                  <div className="flex items-center gap-2">
                    <input type="checkbox" checked={layer.visible} onChange={() => toggleLayer(layer.id)} />
                    <div className="w-3 h-3 rounded-sm" style={{ backgroundColor: layer.color }} />
                    <span className="text-xs font-medium flex-1">{layer.label}</span>
                  </div>
                  {layer.visible && (
                    <div className="mt-1.5 ml-5">
                      <input type="range" min={10} max={100} value={layer.alpha * 100}
                        onChange={e => setLayerAlpha(layer.id, Number(e.target.value) / 100)}
                        className="w-full h-1" />
                      <p className="text-[10px] text-gray-500 mt-0.5">{layer.description}</p>
                    </div>
                  )}
                </div>
              ))}
            </div>
          </div>

          {/* W/L controls */}
          <div className="p-3 border-b border-gray-200">
            <h3 className="text-xs font-bold text-gray-600 uppercase mb-2">Window / Level</h3>
            <label className="text-[11px] block mb-1">Width: {windowLevel.width}
              <input type="range" min={50} max={2000} value={windowLevel.width}
                onChange={e => setWindowLevel(wl => ({ ...wl, width: Number(e.target.value) }))} className="w-full" />
            </label>
            <label className="text-[11px] block">Center: {windowLevel.center}
              <input type="range" min={-500} max={500} value={windowLevel.center}
                onChange={e => setWindowLevel(wl => ({ ...wl, center: Number(e.target.value) }))} className="w-full" />
            </label>
          </div>

          {/* Segmentation metrics */}
          <div className="p-3 border-b border-gray-200">
            <div className="flex items-center justify-between mb-2">
              <h3 className="text-xs font-bold text-gray-600 uppercase">Segmentation Metrics</h3>
              <button onClick={() => setShowMetrics(!showMetrics)} className="text-[10px] text-blue-600">
                {showMetrics ? "Hide" : "Show"}
              </button>
            </div>
            {showMetrics && (
              <div className="space-y-2">
                <table className="w-full text-[10px]">
                  <thead>
                    <tr className="text-gray-500">
                      <th className="text-left py-0.5">Structure</th>
                      <th className="text-right">Dice</th>
                      <th className="text-right">HD95(mm)</th>
                      <th className="text-right">Sens</th>
                      <th className="text-right">Spec</th>
                    </tr>
                  </thead>
                  <tbody>
                    {[
                      { name: "Breast", dice: segMetrics.breastDice, hd: segMetrics.breastHD95, sens: segMetrics.breastSens, spec: segMetrics.breastSpec },
                      { name: "FGT", dice: segMetrics.fgtDice, hd: segMetrics.fgtHD95, sens: segMetrics.fgtSens, spec: segMetrics.fgtSpec },
                      { name: "Vessels", dice: segMetrics.vesselDice, hd: segMetrics.vesselHD95, sens: segMetrics.vesselSens, spec: segMetrics.vesselSpec },
                    ].map(row => (
                      <tr key={row.name} className="border-t border-gray-200">
                        <td className="py-1 font-medium">{row.name}</td>
                        <td className={`text-right ${row.dice >= 0.9 ? "text-green-600" : row.dice >= 0.8 ? "text-yellow-600" : "text-red-600"}`}>
                          {row.dice.toFixed(3)}
                        </td>
                        <td className="text-right text-gray-600">{row.hd.toFixed(1)}</td>
                        <td className="text-right text-gray-600">{(row.sens * 100).toFixed(1)}%</td>
                        <td className="text-right text-gray-600">{(row.spec * 100).toFixed(1)}%</td>
                      </tr>
                    ))}
                  </tbody>
                </table>

                <div className="grid grid-cols-2 gap-2 mt-2">
                  <div className="p-2 bg-gray-100 rounded">
                    <div className="text-[10px] text-gray-500">FGT Volume</div>
                    <div className="text-sm font-bold text-indigo-600">{segMetrics.fgtVolumeCc.toFixed(1)} cc</div>
                  </div>
                  <div className="p-2 bg-gray-100 rounded">
                    <div className="text-[10px] text-gray-500">Vessel Volume</div>
                    <div className="text-sm font-bold text-red-600">{segMetrics.vesselVolumeCc.toFixed(1)} cc</div>
                  </div>
                  <div className="p-2 bg-gray-100 rounded">
                    <div className="text-[10px] text-gray-500">BPE Level</div>
                    <div className={`text-sm font-bold ${segMetrics.bpe === "marked" ? "text-red-600" : segMetrics.bpe === "moderate" ? "text-orange-600" : "text-green-600"}`}>
                      {bpeLabel[segMetrics.bpe]}
                    </div>
                  </div>
                  <div className="p-2 bg-gray-100 rounded">
                    <div className="text-[10px] text-gray-500">Density Impact</div>
                    <div className={`text-sm font-bold ${patient.breastDensity >= "C" ? "text-orange-600" : "text-green-600"}`}>
                      {patient.breastDensity >= "C" ? "Masking risk ↑" : "Low masking"}
                    </div>
                  </div>
                </div>
              </div>
            )}
          </div>

          {/* Pipeline info */}
          <div className="p-3 border-b border-gray-200">
            <h3 className="text-xs font-bold text-gray-600 uppercase mb-2">Two-Stage 3D U-Net Pipeline</h3>
            <div className="space-y-1.5 text-[10px] text-gray-500">
              <div className={`p-1.5 rounded border ${segStage >= 1 ? "border-purple-600 bg-purple-50 text-purple-600" : "border-gray-200"}`}>
                <span className="font-bold">Stage 1:</span> Whole-breast segmentation from DCE-MRI. 3D U-Net with residual connections. Input: 256×256×64 volume. Dice: {segMetrics.breastDice.toFixed(3)}.
              </div>
              <div className={`p-1.5 rounded border ${segStage === 2 ? "border-purple-600 bg-purple-50 text-purple-600" : "border-gray-200"}`}>
                <span className="font-bold">Stage 2:</span> FGT + blood vessel segmentation within breast mask. Multi-class output. FGT Dice: {segMetrics.fgtDice.toFixed(3)}, Vessel Dice: {segMetrics.vesselDice.toFixed(3)}.
              </div>
              <p className="mt-1 text-gray-500">
                Based on: Mazurowski et al., Duke Breast Cancer MRI dataset.
                Training: 100 DCE-MRI cases, 5-fold cross-validation.
                Architecture: 3D U-Net, encoder depth 5, batch norm, LeakyReLU.
              </p>
            </div>
          </div>

          {/* AI insights */}
          <div className="p-3">
            <AIInsightsPanel
              feature="3D Breast FGT & Blood Vessel Segmentation Viewer — Mazurowski Lab Pipeline"
              prompt={`For patient ${patient.id} (age ${patient.age}, ACR density ${patient.breastDensity} — ${densityLabel[patient.breastDensity]}, FGT ${patient.fgtPercentage}%, vascularity ${(patient.vesselDensity * 100).toFixed(0)}%, ${patient.hormoneStatus}, ${patient.geneticRisk}, BPE ${patient.bpe}, ${patient.priorBiopsies} prior biopsies):

Provide quantified tissue composition analysis and clinical implications:

1. FIBROGLANDULAR TISSUE ANALYSIS: Quantify FGT volume (${segMetrics.fgtVolumeCc.toFixed(1)} cc, ${patient.fgtPercentage}% of ${patient.breastVolumeCc} cc breast). Compare to population percentiles by age. FGT percentage thresholds that trigger supplemental screening per ACR. Mammographic sensitivity reduction per density category (A: 87%, B: 78%, C: 64%, D: 48% — Sprague et al., JNCI 2016). Masking risk quantification.

2. VASCULAR ANALYSIS: Vascularity ${(patient.vesselDensity * 100).toFixed(0)}%. Relationship between vessel density and background parenchymal enhancement (BPE: ${patient.bpe}). Evidence linking elevated BPE to breast cancer risk (King et al., Radiology 2011 — 4x risk if marked BPE). Neo-angiogenesis markers. Vessel tortuosity significance.

3. SEGMENTATION QUALITY: Current metrics — Breast Dice ${segMetrics.breastDice.toFixed(3)}, FGT Dice ${segMetrics.fgtDice.toFixed(3)}, Vessel Dice ${segMetrics.vesselDice.toFixed(3)}. How density category ${patient.breastDensity} affects segmentation accuracy. HD95 values and clinical significance.

4. RISK STRATIFICATION: Based on tissue composition, quantify this patient's risk modifiers. How FGT% maps to lifetime breast cancer risk. Guidelines triggered by this profile (NCCN, ACR). Recommended screening protocol (modality, interval, supplemental imaging).

5. RECEPTOR & GENETIC CONTEXT: ${patient.hormoneStatus} — molecular subtype implications for imaging phenotype. ${patient.geneticRisk} — penetrance, recommended surveillance protocol, risk-reducing options.`}
              title="AI Tissue Composition Analysis"
            />
          </div>
        </div>
      </div>
    </div>
  );
}
