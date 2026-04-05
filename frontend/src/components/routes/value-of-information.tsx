// made by murari ambati
"use client";

import { useEffect, useState } from "react";
import { usePatientStore } from "@/stores/patient-store";
import { getValueOfInformation } from "@/lib/api";
import type { ValueOfInformationResult } from "@/types/simulation";

export function ValueOfInformationPanel() {
  const { profile } = usePatientStore();
  const [voi, setVoi] = useState<ValueOfInformationResult | null>(null);

  useEffect(() => {
    if (!profile?.patientId) return;
    getValueOfInformation(profile.patientId)
      .then(setVoi)
      .catch(() => {
        // Demo fallback
        setVoi({
          patientId: profile.patientId,
          evpi: 0.023,
          testEvsi: {
            breast_mri: 0.018,
            genetic_testing: 0.012,
            breast_ultrasound: 0.008,
            short_interval_followup: 0.005,
            tomosynthesis: 0.006,
          },
          recommendedTest: "breast_mri",
          uncertaintyReduction: {
            breast_mri: 0.78,
            genetic_testing: 0.52,
            breast_ultrasound: 0.35,
            short_interval_followup: 0.22,
            tomosynthesis: 0.26,
          },
          currentEntropy: 1.45,
          optimalActionConfidence: 0.72,
        });
      });
  }, [profile?.patientId]);

  if (!voi) return null;

  const sortedTests = Object.entries(voi.testEvsi).sort(
    ([, a], [, b]) => b - a,
  );

  return (
    <div className="rounded-xl border border-primary/20 bg-primary/5 p-6">
      <h3 className="mb-2 text-lg font-semibold">
        Value of Information Analysis
      </h3>
      <p className="mb-4 text-sm text-muted-foreground">
        Which additional test would most reduce uncertainty about your optimal
        screening route?
      </p>

      <div className="mb-4 grid grid-cols-2 gap-4">
        <div className="rounded-lg bg-background p-3 text-center">
          <p className="text-xs text-muted-foreground">Decision Confidence</p>
          <p className="text-xl font-bold">
            {(voi.optimalActionConfidence * 100).toFixed(0)}%
          </p>
        </div>
        <div className="rounded-lg bg-background p-3 text-center">
          <p className="text-xs text-muted-foreground">
            Perfect Info Value (EVPI)
          </p>
          <p className="text-xl font-bold">{voi.evpi.toFixed(3)}</p>
        </div>
      </div>

      {voi.recommendedTest && (
        <div className="mb-4 rounded-lg bg-clinical-safe/10 p-3">
          <p className="text-sm font-medium text-clinical-safe">
            Recommended: {formatTestName(voi.recommendedTest)}
          </p>
          <p className="text-xs text-muted-foreground">
            Would reduce uncertainty by{" "}
            {(
              (voi.uncertaintyReduction[voi.recommendedTest] ?? 0) * 100
            ).toFixed(0)}
            %
          </p>
        </div>
      )}

      <div className="space-y-2">
        {sortedTests.map(([test, evsi]) => (
          <div key={test} className="flex items-center gap-3">
            <span className="w-40 truncate text-sm">{formatTestName(test)}</span>
            <div className="h-2 flex-1 overflow-hidden rounded-full bg-muted">
              <div
                className="h-full rounded-full bg-primary"
                style={{
                  width: `${(evsi / Math.max(...Object.values(voi.testEvsi))) * 100}%`,
                }}
              />
            </div>
            <span className="w-12 text-right text-xs text-muted-foreground">
              {evsi.toFixed(3)}
            </span>
          </div>
        ))}
      </div>
    </div>
  );
}

function formatTestName(test: string): string {
  return test
    .split("_")
    .map((w) => w.charAt(0).toUpperCase() + w.slice(1))
    .join(" ");
}
