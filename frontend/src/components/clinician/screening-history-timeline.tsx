// made by murari ambati
"use client";

export function ScreeningHistoryTimeline() {
  const events = [
    { year: 2014, age: 40, result: "BI-RADS 1", modality: "Mammo", outcome: "normal" },
    { year: 2016, age: 42, result: "BI-RADS 2", modality: "Mammo", outcome: "normal" },
    { year: 2018, age: 44, result: "BI-RADS 1", modality: "Mammo", outcome: "normal" },
    { year: 2020, age: 46, result: "BI-RADS 2", modality: "Mammo", outcome: "normal" },
    { year: 2022, age: 48, result: "BI-RADS 1", modality: "Mammo", outcome: "normal" },
  ];

  return (
    <div className="rounded-xl border p-6">
      <h3 className="mb-4 text-lg font-semibold">Screening History</h3>
      <div className="relative ml-3 border-l-2 border-muted pl-6">
        {events.map((event, i) => (
          <div key={i} className="relative mb-4 last:mb-0">
            <div className="absolute -left-[27px] h-3 w-3 rounded-full border-2 border-clinical-safe bg-clinical-safe" />
            <div className="flex items-baseline justify-between">
              <div>
                <span className="text-sm font-medium">
                  {event.year} (Age {event.age})
                </span>
                <p className="text-xs text-muted-foreground">
                  {event.modality} — {event.result}
                </p>
              </div>
            </div>
          </div>
        ))}
      </div>
    </div>
  );
}
