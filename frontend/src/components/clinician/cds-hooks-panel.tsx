// made by murari ambati
"use client";

export function CdsHooksPanel() {
  const cards = [
    {
      summary: "Mammography screening due",
      detail: "Patient is 50 years old. Last screening mammogram was 26 months ago. Based on risk profile, annual mammography is recommended.",
      indicator: "info" as const,
      source: "ScreenRoute CDS Service v1.0",
      suggestions: [
        {
          label: "Order Screening Mammogram",
          action: "create",
          resource: "ServiceRequest",
        },
      ],
    },
    {
      summary: "Consider supplemental breast MRI",
      detail: "Patient has heterogeneously dense breasts (Category C). Value of Information analysis indicates breast MRI would reduce screening route uncertainty by 78%.",
      indicator: "warning" as const,
      source: "ScreenRoute VoI Analysis",
      suggestions: [
        {
          label: "Order Breast MRI",
          action: "create",
          resource: "ServiceRequest",
        },
      ],
    },
  ];

  const indicatorColors = {
    info: "border-clinical-info bg-clinical-info/5",
    warning: "border-clinical-caution bg-clinical-caution/5",
    critical: "border-clinical-alert bg-clinical-alert/5",
  };

  return (
    <div className="space-y-4">
      <div className="flex items-center justify-between">
        <h3 className="text-lg font-semibold">CDS Hooks — Decision Support Cards</h3>
        <span className="rounded-full bg-muted px-2 py-0.5 text-xs text-muted-foreground">
          HL7 CDS Hooks v2.0
        </span>
      </div>

      {cards.map((card, i) => (
        <div
          key={i}
          className={`rounded-lg border-l-4 p-4 ${indicatorColors[card.indicator]}`}
        >
          <p className="font-medium">{card.summary}</p>
          <p className="mt-1 text-sm text-muted-foreground">{card.detail}</p>
          <p className="mt-2 text-xs text-muted-foreground">
            Source: {card.source}
          </p>
          <div className="mt-3 flex gap-2">
            {card.suggestions.map((sug, j) => (
              <button
                key={j}
                className="rounded-md bg-primary px-3 py-1.5 text-sm font-medium text-primary-foreground hover:bg-primary/90"
              >
                {sug.label}
              </button>
            ))}
          </div>
        </div>
      ))}

      <div className="rounded-lg border p-4">
        <h4 className="mb-2 text-sm font-medium">SMART on FHIR Context</h4>
        <div className="grid grid-cols-2 gap-2 text-xs">
          <div>
            <span className="text-muted-foreground">Launch:</span>{" "}
            <span className="font-mono">EHR Launch</span>
          </div>
          <div>
            <span className="text-muted-foreground">FHIR Server:</span>{" "}
            <span className="font-mono">localhost:8080/fhir</span>
          </div>
          <div>
            <span className="text-muted-foreground">Scopes:</span>{" "}
            <span className="font-mono">patient/*.read</span>
          </div>
          <div>
            <span className="text-muted-foreground">Hook:</span>{" "}
            <span className="font-mono">patient-view</span>
          </div>
        </div>
      </div>
    </div>
  );
}
