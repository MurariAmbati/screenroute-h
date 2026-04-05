// made by murari ambati
"use client";

import type { RiskAssessment } from "@/types/clinical";

interface RiskResultsProps {
  assessment: RiskAssessment;
}

const RISK_COLORS: Record<string, string> = {
  average: "text-risk-average",
  intermediate: "text-risk-intermediate",
  high: "text-risk-high",
  very_high: "text-risk-very_high",
};

const RISK_LABELS: Record<string, string> = {
  average: "Average Risk",
  intermediate: "Intermediate Risk",
  high: "High Risk",
  very_high: "Very High Risk",
};

export function RiskResults({ assessment }: RiskResultsProps) {
  return (
    <div className="space-y-6">
      {/* Risk Category Banner */}
      <div className="rounded-xl border p-6 text-center">
        <p className="mb-2 text-sm text-muted-foreground">Risk Category</p>
        <p className={`text-3xl font-bold ${RISK_COLORS[assessment.riskCategory]}`}>
          {RISK_LABELS[assessment.riskCategory]}
        </p>
      </div>

      {/* Risk Estimates */}
      <div className="grid gap-4 sm:grid-cols-3">
        <RiskCard
          label="5-Year Risk"
          value={assessment.fiveYearRisk}
          interval={assessment.conformalInterval}
        />
        <RiskCard
          label="10-Year Risk"
          value={assessment.tenYearRisk}
          interval={null}
        />
        <RiskCard
          label="Lifetime Risk"
          value={assessment.lifetimeRisk}
          interval={null}
        />
      </div>

      {/* Model Comparison */}
      <div className="rounded-xl border p-6">
        <h3 className="mb-4 text-lg font-semibold">Model Scores</h3>
        <div className="space-y-3">
          {Object.entries(assessment.modelScores).map(([model, score]) => (
            <div key={model} className="flex items-center justify-between">
              <span className="text-sm capitalize">{model.replace("_", " ")}</span>
              <div className="flex items-center gap-3">
                <div className="h-2 w-32 overflow-hidden rounded-full bg-muted">
                  <div
                    className="h-full rounded-full bg-primary"
                    style={{ width: `${Math.min(score * 500, 100)}%` }}
                  />
                </div>
                <span className="w-16 text-right text-sm font-medium">
                  {(score * 100).toFixed(1)}%
                </span>
              </div>
            </div>
          ))}
        </div>
      </div>

      {/* Conformal Interval */}
      {assessment.conformalInterval && (
        <div className="rounded-xl border border-primary/20 bg-primary/5 p-6">
          <h3 className="mb-2 text-lg font-semibold">Uncertainty Interval</h3>
          <p className="text-sm text-muted-foreground">
            {(assessment.conformalInterval.confidence * 100).toFixed(0)}%
            conformal prediction interval for 5-year risk:
          </p>
          <p className="mt-2 text-lg font-medium">
            {(assessment.conformalInterval.lower * 100).toFixed(2)}% –{" "}
            {(assessment.conformalInterval.upper * 100).toFixed(2)}%
          </p>
        </div>
      )}
    </div>
  );
}

function RiskCard({
  label,
  value,
  interval,
}: {
  label: string;
  value: number;
  interval: { lower: number; upper: number; confidence: number } | null;
}) {
  return (
    <div className="rounded-lg border p-4 text-center">
      <p className="text-sm text-muted-foreground">{label}</p>
      <p className="text-2xl font-bold">{(value * 100).toFixed(1)}%</p>
      {interval && (
        <p className="mt-1 text-xs text-muted-foreground">
          [{(interval.lower * 100).toFixed(1)}% – {(interval.upper * 100).toFixed(1)}%]
        </p>
      )}
    </div>
  );
}
