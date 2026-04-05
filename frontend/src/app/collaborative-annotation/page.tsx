// made by murari ambati
"use client";

import { useState, useRef, useCallback, useEffect } from "react";
import { MousePointer, Circle, Square, Pencil, MoveHorizontal, Check } from "lucide-react";
import { AIInsightsPanel } from "@/components/ai-insights-panel";

interface AnnotationMark {
  id: string;
  type: "point" | "rectangle" | "freehand" | "measurement";
  points: Array<{ x: number; y: number }>;
  label: string;
  bi_rads?: number;
  confidence?: number;
  author: string;
  timestamp: string;
  color: string;
  ai_suggested: boolean;
}

interface AnnotationSession {
  image_id: string;
  annotators: string[];
  consensus_status: "pending" | "in_progress" | "agreed" | "disagreement";
  agreement_score: number;
}

const COLORS = ["#3b82f6", "#ef4444", "#22c55e", "#eab308", "#a855f7", "#ec4899"];
const DEMO_ANNOTATIONS: AnnotationMark[] = [
  { id: "ai-1", type: "rectangle", points: [{ x: 180, y: 160 }, { x: 240, y: 220 }], label: "Mass", bi_rads: 4, confidence: 0.87, author: "AI Model v3.2", timestamp: "2024-03-15T10:30:00Z", color: "#a855f7", ai_suggested: true },
  { id: "ai-2", type: "point", points: [{ x: 350, y: 280 }], label: "Calcification cluster", bi_rads: 3, confidence: 0.72, author: "AI Model v3.2", timestamp: "2024-03-15T10:30:00Z", color: "#a855f7", ai_suggested: true },
  { id: "rad-1", type: "rectangle", points: [{ x: 175, y: 155 }, { x: 250, y: 230 }], label: "Irregular mass", bi_rads: 4, author: "Dr. Garcia", timestamp: "2024-03-15T11:15:00Z", color: "#3b82f6", ai_suggested: false },
];

export default function CollaborativeAnnotation() {
  const canvasRef = useRef<HTMLCanvasElement>(null);
  const [annotations, setAnnotations] = useState<AnnotationMark[]>(DEMO_ANNOTATIONS);
  const [currentTool, setCurrentTool] = useState<"pointer" | "point" | "rectangle" | "freehand" | "measure">("pointer");
  const [currentUser] = useState("Dr. Smith");
  const [showAI, setShowAI] = useState(true);
  const [showHuman, setShowHuman] = useState(true);
  const [selectedAnnotation, setSelectedAnnotation] = useState<AnnotationMark | null>(null);
  const [isDrawing, setIsDrawing] = useState(false);
  const [drawStart, setDrawStart] = useState<{ x: number; y: number } | null>(null);
  const [session] = useState<AnnotationSession>({
    image_id: "MG-2024-0315-RCC",
    annotators: ["Dr. Garcia", "Dr. Smith", "AI Model v3.2"],
    consensus_status: "in_progress",
    agreement_score: 0.78,
  });

  const renderCanvas = useCallback(() => {
    const canvas = canvasRef.current;
    if (!canvas) return;
    const ctx = canvas.getContext("2d");
    if (!ctx) return;

    ctx.clearRect(0, 0, canvas.width, canvas.height);

    // Simulated mammogram background
    ctx.fillStyle = "#111";
    ctx.fillRect(0, 0, canvas.width, canvas.height);

    // Breast tissue simulation
    const gradient = ctx.createRadialGradient(250, 250, 50, 250, 250, 200);
    gradient.addColorStop(0, "#555");
    gradient.addColorStop(0.3, "#444");
    gradient.addColorStop(0.6, "#333");
    gradient.addColorStop(1, "#111");
    ctx.fillStyle = gradient;
    ctx.beginPath();
    ctx.ellipse(250, 250, 200, 220, 0, 0, Math.PI * 2);
    ctx.fill();

    // Add texture
    for (let i = 0; i < 200; i++) {
      const x = 100 + Math.random() * 300;
      const y = 80 + Math.random() * 340;
      ctx.fillStyle = `rgba(255, 255, 255, ${Math.random() * 0.08})`;
      ctx.fillRect(x, y, 2 + Math.random() * 4, 2 + Math.random() * 4);
    }

    // Render annotations
    const visibleAnnotations = annotations.filter((a) =>
      (a.ai_suggested && showAI) || (!a.ai_suggested && showHuman)
    );

    visibleAnnotations.forEach((ann) => {
      ctx.strokeStyle = ann.color;
      ctx.lineWidth = selectedAnnotation?.id === ann.id ? 3 : 1.5;

      if (ann.type === "rectangle" && ann.points.length === 2) {
        const [p1, p2] = ann.points;
        ctx.strokeRect(p1.x, p1.y, p2.x - p1.x, p2.y - p1.y);
        ctx.fillStyle = `${ann.color}15`;
        ctx.fillRect(p1.x, p1.y, p2.x - p1.x, p2.y - p1.y);

        // Label
        ctx.fillStyle = ann.color;
        ctx.font = "10px Inter, sans-serif";
        const labelText = ann.bi_rads ? `${ann.label} (BI-RADS ${ann.bi_rads})` : ann.label;
        ctx.fillText(labelText, p1.x, p1.y - 4);
        if (ann.confidence) {
          ctx.fillStyle = `${ann.color}aa`;
          ctx.fillText(`${(ann.confidence * 100).toFixed(0)}% conf`, p1.x, p2.y + 12);
        }
      } else if (ann.type === "point") {
        const p = ann.points[0];
        ctx.beginPath();
        ctx.arc(p.x, p.y, 8, 0, Math.PI * 2);
        ctx.stroke();
        ctx.beginPath();
        ctx.arc(p.x, p.y, 2, 0, Math.PI * 2);
        ctx.fillStyle = ann.color;
        ctx.fill();

        ctx.fillStyle = ann.color;
        ctx.font = "10px Inter, sans-serif";
        ctx.fillText(ann.label, p.x + 12, p.y + 4);
      } else if (ann.type === "freehand" && ann.points.length > 1) {
        ctx.beginPath();
        ctx.moveTo(ann.points[0].x, ann.points[0].y);
        ann.points.slice(1).forEach((p) => ctx.lineTo(p.x, p.y));
        ctx.stroke();
      }

      // Author tag
      if (ann.points.length > 0) {
        const p = ann.points[ann.points.length - 1];
        ctx.fillStyle = "#888";
        ctx.font = "8px Inter, sans-serif";
        ctx.fillText(ann.author, p.x + (ann.type === "rectangle" ? 0 : 12), p.y + (ann.type === "rectangle" ? 24 : 16));
      }
    });
  }, [annotations, selectedAnnotation, showAI, showHuman]);

  useEffect(() => {
    renderCanvas();
  }, [renderCanvas]);

  useEffect(() => {
    const canvas = canvasRef.current;
    if (!canvas) return;
    canvas.width = 500;
    canvas.height = 500;
    renderCanvas();
  }, [renderCanvas]);

  const handleMouseDown = (e: React.MouseEvent) => {
    if (currentTool === "pointer") return;
    const canvas = canvasRef.current;
    if (!canvas) return;
    const rect = canvas.getBoundingClientRect();
    const x = ((e.clientX - rect.left) / rect.width) * canvas.width;
    const y = ((e.clientY - rect.top) / rect.height) * canvas.height;

    if (currentTool === "point") {
      const newAnn: AnnotationMark = {
        id: `user-${Date.now()}`,
        type: "point",
        points: [{ x, y }],
        label: "Finding",
        author: currentUser,
        timestamp: new Date().toISOString(),
        color: COLORS[annotations.length % COLORS.length],
        ai_suggested: false,
      };
      setAnnotations((prev) => [...prev, newAnn]);
    } else if (currentTool === "rectangle") {
      setIsDrawing(true);
      setDrawStart({ x, y });
    }
  };

  const handleMouseUp = (e: React.MouseEvent) => {
    if (!isDrawing || !drawStart) return;
    const canvas = canvasRef.current;
    if (!canvas) return;
    const rect = canvas.getBoundingClientRect();
    const x = ((e.clientX - rect.left) / rect.width) * canvas.width;
    const y = ((e.clientY - rect.top) / rect.height) * canvas.height;

    if (Math.abs(x - drawStart.x) > 5 && Math.abs(y - drawStart.y) > 5) {
      const newAnn: AnnotationMark = {
        id: `user-${Date.now()}`,
        type: "rectangle",
        points: [drawStart, { x, y }],
        label: "ROI",
        author: currentUser,
        timestamp: new Date().toISOString(),
        color: COLORS[annotations.length % COLORS.length],
        ai_suggested: false,
      };
      setAnnotations((prev) => [...prev, newAnn]);
    }
    setIsDrawing(false);
    setDrawStart(null);
  };

  return (
    <div className="container mx-auto px-4 py-8">
      <div className="max-w-7xl mx-auto">
        <div className="flex items-center justify-between mb-6">
          <div>
            <h1 className="text-2xl font-bold">Collaborative Annotation</h1>
            <p className="text-gray-500 text-sm">
              Multi-reader annotation with AI assistance · {session.image_id}
            </p>
          </div>
          <div className="flex items-center gap-3">
            <div className={`px-3 py-1 rounded-full text-xs ${
              session.consensus_status === "agreed"
                ? "bg-green-100 text-green-600"
                : session.consensus_status === "in_progress"
                ? "bg-yellow-100 text-yellow-600"
                : "bg-gray-100 text-gray-500"
            }`}>
              {session.consensus_status === "in_progress" ? "In Progress" : session.consensus_status}
            </div>
            <div className="text-xs text-gray-500">
              Agreement: <span className="font-semibold text-gray-900">{(session.agreement_score * 100).toFixed(0)}%</span>
            </div>
          </div>
        </div>

        <div className="grid grid-cols-12 gap-6">
          {/* Toolbar */}
          <div className="col-span-1">
            <div className="flex flex-col gap-1.5 p-2 bg-white rounded-lg border border-gray-200">
              {([
                { tool: "pointer" as const, label: <MousePointer className="h-4 w-4" />, title: "Select" },
                { tool: "point" as const, label: <Circle className="h-4 w-4" />, title: "Point" },
                { tool: "rectangle" as const, label: <Square className="h-4 w-4" />, title: "Rectangle" },
                { tool: "freehand" as const, label: <Pencil className="h-4 w-4" />, title: "Freehand" },
                { tool: "measure" as const, label: <MoveHorizontal className="h-4 w-4" />, title: "Measure" },
              ]).map(({ tool: t, label, title }) => (
                <button
                  key={t}
                  onClick={() => setCurrentTool(t)}
                  title={title}
                  className={`w-10 h-10 flex items-center justify-center text-lg rounded transition-colors ${
                    currentTool === t
                      ? "bg-blue-600 text-white"
                      : "bg-gray-100 text-gray-500 hover:bg-gray-200"
                  }`}
                >
                  {label}
                </button>
              ))}
            </div>
          </div>

          {/* Canvas */}
          <div className="col-span-7">
            <div className="bg-white rounded-lg border border-gray-200 p-2">
              <canvas
                ref={canvasRef}
                onMouseDown={handleMouseDown}
                onMouseUp={handleMouseUp}
                className="w-full rounded cursor-crosshair"
                style={{ imageRendering: "pixelated" }}
              />
            </div>

            {/* Visibility toggles */}
            <div className="flex gap-4 mt-3">
              <label className="flex items-center gap-1.5 text-xs">
                <input
                  type="checkbox"
                  checked={showAI}
                  onChange={(e) => setShowAI(e.target.checked)}
                />
                <span className="text-purple-600">AI Annotations</span>
              </label>
              <label className="flex items-center gap-1.5 text-xs">
                <input
                  type="checkbox"
                  checked={showHuman}
                  onChange={(e) => setShowHuman(e.target.checked)}
                />
                <span className="text-blue-600">Human Annotations</span>
              </label>
            </div>
          </div>

          {/* Right panel */}
          <div className="col-span-4 space-y-4">
            {/* Annotators */}
            <div className="p-4 bg-white rounded-lg border border-gray-200">
              <h3 className="text-xs font-semibold text-gray-500 uppercase mb-2">Annotators</h3>
              <div className="space-y-1.5">
                {session.annotators.map((name) => (
                  <div key={name} className="flex items-center gap-2 text-xs">
                    <div className={`w-2 h-2 rounded-full ${
                      name.includes("AI") ? "bg-purple-500" : "bg-green-500"
                    }`} />
                    <span>{name}</span>
                    {name === currentUser && (
                      <span className="text-[10px] px-1.5 py-0.5 bg-blue-100 text-blue-600 rounded-full">
                        You
                      </span>
                    )}
                  </div>
                ))}
              </div>
            </div>

            {/* Annotation list */}
            <div className="p-4 bg-white rounded-lg border border-gray-200">
              <h3 className="text-xs font-semibold text-gray-500 uppercase mb-2">
                Annotations ({annotations.length})
              </h3>
              <div className="space-y-2 max-h-80 overflow-y-auto">
                {annotations.map((ann) => (
                  <div
                    key={ann.id}
                    onClick={() => setSelectedAnnotation(selectedAnnotation?.id === ann.id ? null : ann)}
                    className={`p-2 rounded border cursor-pointer transition-colors text-xs ${
                      selectedAnnotation?.id === ann.id
                        ? "border-blue-600 bg-blue-100/20"
                        : "border-gray-200 bg-gray-100 hover:border-gray-300"
                    }`}
                  >
                    <div className="flex items-center gap-2 mb-1">
                      <div className="w-2 h-2 rounded-full" style={{ backgroundColor: ann.color }} />
                      <span className="font-medium">{ann.label}</span>
                      {ann.ai_suggested && (
                        <span className="text-[10px] px-1 py-0.5 bg-purple-100 text-purple-300 rounded">AI</span>
                      )}
                      {ann.bi_rads && (
                        <span className="text-[10px] px-1 py-0.5 bg-gray-700 rounded">
                          BI-RADS {ann.bi_rads}
                        </span>
                      )}
                    </div>
                    <div className="text-gray-500">
                      {ann.author} · {ann.type}
                      {ann.confidence && ` · ${(ann.confidence * 100).toFixed(0)}%`}
                    </div>
                  </div>
                ))}
              </div>
            </div>

            {/* Selected annotation actions */}
            {selectedAnnotation && (
              <div className="p-4 bg-white rounded-lg border border-gray-200">
                <h3 className="text-xs font-semibold text-gray-500 uppercase mb-2">
                  Annotation Detail
                </h3>
                <div className="space-y-2 text-xs">
                  <label className="block">
                    Label
                    <input
                      type="text"
                      value={selectedAnnotation.label}
                      onChange={(e) => {
                        const newLabel = e.target.value;
                        setAnnotations((prev) =>
                          prev.map((a) => (a.id === selectedAnnotation.id ? { ...a, label: newLabel } : a))
                        );
                        setSelectedAnnotation((prev) => prev ? { ...prev, label: newLabel } : null);
                      }}
                      className="w-full mt-1 bg-gray-50 border border-gray-200 rounded px-2 py-1"
                    />
                  </label>
                  <label className="block">
                    BI-RADS
                    <select
                      value={selectedAnnotation.bi_rads || 0}
                      onChange={(e) => {
                        const newBiRads = parseInt(e.target.value);
                        setAnnotations((prev) =>
                          prev.map((a) => (a.id === selectedAnnotation.id ? { ...a, bi_rads: newBiRads } : a))
                        );
                        setSelectedAnnotation((prev) => prev ? { ...prev, bi_rads: newBiRads } : null);
                      }}
                      className="w-full mt-1 bg-gray-50 border border-gray-200 rounded px-2 py-1"
                    >
                      {[0, 1, 2, 3, 4, 5, 6].map((v) => (
                        <option key={v} value={v}>BI-RADS {v}</option>
                      ))}
                    </select>
                  </label>
                  <div className="flex gap-2 pt-1">
                    {selectedAnnotation.ai_suggested && (
                      <button className="px-2 py-1 bg-green-800 hover:bg-green-700 rounded text-[10px] flex items-center gap-1">
                        <Check className="h-3 w-3" /> Accept AI
                      </button>
                    )}
                    <button
                      onClick={() => {
                        setAnnotations((prev) => prev.filter((a) => a.id !== selectedAnnotation.id));
                        setSelectedAnnotation(null);
                      }}
                      className="px-2 py-1 bg-red-800 hover:bg-red-700 rounded text-[10px]"
                    >
                      Delete
                    </button>
                  </div>
                </div>
              </div>
            )}
          </div>
        </div>

        <AIInsightsPanel
          feature="Collaborative DICOM Annotation"
          prompt="Provide detailed insights for a multi-user DICOM annotation tool for breast cancer screening. Include: 1) BI-RADS annotation standards (mass shape, margin, density; calcification morphology, distribution), 2) Inter-reader agreement metrics (kappa statistics, concordance rates for BI-RADS categories), 3) AI-assisted annotation accuracy benchmarks (sensitivity/specificity for mass detection, calcification detection, architectural distortion), 4) Best practices for multi-reader studies (independent double reading, arbitration, consensus), 5) Quality assurance metrics (annotation completeness, accuracy vs pathology ground truth), 6) FDA-cleared AI annotation tools and their performance characteristics. Include specific BI-RADS descriptors and example concordance statistics."
          title="AI Annotation Insights"
        />
      </div>
    </div>
  );
}
