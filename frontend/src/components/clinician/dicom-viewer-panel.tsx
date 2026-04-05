// made by murari ambati
"use client";

import { useImagingStore } from "@/stores/imaging-store";

/**
 * DICOM viewer panel using Cornerstone.js.
 *
 * In production, this initializes Cornerstone.js core + tools + DICOM image loader,
 * connects to Orthanc PACS via WADO-RS, and renders mammography images with
 * standard radiology tools (window/level, zoom, pan, annotations).
 */
export function DicomViewerPanel() {
  const { aiOverlayVisible, toggleAiOverlay } = useImagingStore();

  return (
    <div className="space-y-4">
      <div className="flex items-center justify-between">
        <h3 className="text-lg font-semibold">DICOM Mammography Viewer</h3>
        <div className="flex items-center gap-4">
          <button
            onClick={toggleAiOverlay}
            className={`rounded-md px-3 py-1.5 text-sm font-medium transition-colors ${
              aiOverlayVisible
                ? "bg-clinical-alert/10 text-clinical-alert"
                : "bg-muted text-muted-foreground"
            }`}
          >
            {aiOverlayVisible ? "AI Overlay ON" : "AI Overlay OFF"}
          </button>
          <select className="rounded-md border px-2 py-1 text-sm">
            <option>4-View Layout</option>
            <option>2-View (CC)</option>
            <option>2-View (MLO)</option>
            <option>Single View</option>
          </select>
        </div>
      </div>

      {/* Cornerstone.js viewport grid */}
      <div className="grid grid-cols-2 gap-2">
        <ViewportPlaceholder label="L CC" />
        <ViewportPlaceholder label="R CC" />
        <ViewportPlaceholder label="L MLO" />
        <ViewportPlaceholder label="R MLO" />
      </div>

      {/* Toolbar */}
      <div className="flex gap-2 rounded-lg bg-muted p-2">
        {["W/L", "Zoom", "Pan", "Measure", "Annotate", "Reset"].map((tool) => (
          <button
            key={tool}
            className="rounded-md px-3 py-1.5 text-xs font-medium hover:bg-background"
          >
            {tool}
          </button>
        ))}
      </div>

      {aiOverlayVisible && (
        <div className="rounded-lg border border-clinical-alert/30 bg-clinical-alert/5 p-3">
          <p className="text-sm font-medium text-clinical-alert">
            AI Analysis Results
          </p>
          <div className="mt-2 grid grid-cols-2 gap-4 text-sm">
            <div>
              <p className="text-muted-foreground">BI-RADS Prediction</p>
              <p className="font-medium">BI-RADS 2 (Benign) — 94% confidence</p>
            </div>
            <div>
              <p className="text-muted-foreground">Density Classification</p>
              <p className="font-medium">Category C — 88% confidence</p>
            </div>
            <div>
              <p className="text-muted-foreground">Lesion Detection</p>
              <p className="font-medium">No suspicious findings</p>
            </div>
            <div>
              <p className="text-muted-foreground">GradCAM Overlay</p>
              <p className="font-medium">Heatmap active on all views</p>
            </div>
          </div>
        </div>
      )}
    </div>
  );
}

function ViewportPlaceholder({ label }: { label: string }) {
  return (
    <div className="flex h-64 items-center justify-center rounded-lg bg-black text-white">
      <div className="text-center">
        <p className="text-lg font-medium">{label}</p>
        <p className="mt-1 text-xs text-gray-400">
          Cornerstone.js viewport
          <br />
          WADO-RS connection to Orthanc
        </p>
      </div>
    </div>
  );
}
