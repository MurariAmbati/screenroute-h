// made by murari ambati
"use client";

import { useSimulationStore } from "@/stores/simulation-store";

export function RouteTimeline() {
  const { selectedPolicy } = useSimulationStore();

  const timelineEvents = [
    { age: 40, action: "Mammogram", status: "completed" },
    { age: 42, action: "Mammogram", status: "completed" },
    { age: 44, action: "Mammogram", status: "completed" },
    { age: 46, action: "Mammogram", status: "completed" },
    { age: 48, action: "Mammogram", status: "completed" },
    { age: 50, action: selectedPolicy?.modality === "mammogram" ? "Mammogram" : "Mammogram + MRI", status: "next" },
    { age: 50 + (selectedPolicy?.intervalMonths ?? 24) / 12, action: "Projected", status: "future" },
  ];

  return (
    <div className="rounded-xl border p-6">
      <h3 className="mb-4 text-lg font-semibold">Screening Timeline</h3>
      <div className="relative ml-4 border-l-2 border-muted pl-6">
        {timelineEvents.map((event, i) => (
          <div key={i} className="relative mb-6 last:mb-0">
            <div
              className={`absolute -left-[31px] h-4 w-4 rounded-full border-2 ${
                event.status === "completed"
                  ? "border-primary bg-primary"
                  : event.status === "next"
                    ? "animate-pulse-risk border-clinical-safe bg-clinical-safe"
                    : "border-muted-foreground bg-muted"
              }`}
            />
            <div className="flex items-baseline justify-between">
              <div>
                <span className="font-medium">Age {Math.round(event.age)}</span>
                <span className="ml-2 text-sm text-muted-foreground">
                  {event.action}
                </span>
              </div>
              {event.status === "next" && (
                <span className="rounded-full bg-clinical-safe/10 px-2 py-0.5 text-xs font-medium text-clinical-safe">
                  Recommended
                </span>
              )}
            </div>
          </div>
        ))}
      </div>
    </div>
  );
}
