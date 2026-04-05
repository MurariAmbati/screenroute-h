// made by murari ambati
"use client";

import { usePatientStore } from "@/stores/patient-store";

export function PatientSummaryPanel() {
  const { profile, riskAssessment } = usePatientStore();

  const displayProfile = profile ?? {
    patientId: "DEMO-001",
    age: 50,
    raceEthnicity: "asian",
    breastDensity: "b",
    familyHistoryFirstDegree: 0,
    menopauseStatus: "peri",
  };

  return (
    <div className="rounded-xl border p-6">
      <h3 className="mb-4 text-lg font-semibold">Patient Summary</h3>
      <dl className="space-y-3">
        <SummaryRow label="Patient ID" value={displayProfile.patientId} />
        <SummaryRow label="Age" value={String(displayProfile.age)} />
        <SummaryRow label="Race/Ethnicity" value={displayProfile.raceEthnicity} />
        <SummaryRow
          label="Breast Density"
          value={`Category ${displayProfile.breastDensity?.toUpperCase()}`}
        />
        <SummaryRow
          label="Family History (1°)"
          value={String(displayProfile.familyHistoryFirstDegree)}
        />
        <SummaryRow
          label="Menopause"
          value={displayProfile.menopauseStatus}
        />
        {riskAssessment && (
          <>
            <hr />
            <SummaryRow
              label="5-Year Risk"
              value={`${(riskAssessment.fiveYearRisk * 100).toFixed(1)}%`}
              highlight
            />
            <SummaryRow
              label="Lifetime Risk"
              value={`${(riskAssessment.lifetimeRisk * 100).toFixed(1)}%`}
              highlight
            />
            <SummaryRow
              label="Risk Category"
              value={riskAssessment.riskCategory.replace("_", " ")}
              highlight
            />
          </>
        )}
      </dl>
    </div>
  );
}

function SummaryRow({
  label,
  value,
  highlight,
}: {
  label: string;
  value: string;
  highlight?: boolean;
}) {
  return (
    <div className="flex justify-between">
      <dt className="text-sm text-muted-foreground">{label}</dt>
      <dd
        className={`text-sm capitalize ${highlight ? "font-semibold text-primary" : "font-medium"}`}
      >
        {value}
      </dd>
    </div>
  );
}
