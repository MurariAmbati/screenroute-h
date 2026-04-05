// made by murari ambati
"use client";

export function OutcomeSummary() {
  const outcomes = [
    { policy: "No Screening", cancersDetected: 0, falsePositives: 0, overdiagnosis: 0, screens: 0 },
    { policy: "USPSTF", cancersDetected: 64, falsePositives: 90, overdiagnosis: 8, screens: 850 },
    { policy: "ACS", cancersDetected: 73, falsePositives: 120, overdiagnosis: 12, screens: 1100 },
    { policy: "ACR", cancersDetected: 76, falsePositives: 130, overdiagnosis: 14, screens: 1400 },
    { policy: "ScreenRoute", cancersDetected: 80, falsePositives: 95, overdiagnosis: 9, screens: 980 },
  ];

  return (
    <div className="rounded-xl border p-6">
      <h3 className="mb-4 text-lg font-semibold">
        Projected Outcomes per 1,000 Women
      </h3>
      <div className="space-y-4">
        {outcomes.map((o) => (
          <div
            key={o.policy}
            className={`rounded-lg border p-3 ${
              o.policy === "ScreenRoute" ? "border-primary bg-primary/5" : ""
            }`}
          >
            <p className="mb-2 font-medium">{o.policy}</p>
            <div className="grid grid-cols-4 gap-2 text-center text-xs">
              <div>
                <p className="text-muted-foreground">Detected</p>
                <p className="font-semibold text-clinical-safe">
                  {o.cancersDetected}
                </p>
              </div>
              <div>
                <p className="text-muted-foreground">False Pos</p>
                <p className="font-semibold text-risk-intermediate">
                  {o.falsePositives}
                </p>
              </div>
              <div>
                <p className="text-muted-foreground">Overdiag</p>
                <p className="font-semibold text-risk-high">{o.overdiagnosis}</p>
              </div>
              <div>
                <p className="text-muted-foreground">Screens</p>
                <p className="font-semibold">{o.screens}</p>
              </div>
            </div>
          </div>
        ))}
      </div>
    </div>
  );
}
