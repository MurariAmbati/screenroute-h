// made by murari ambati
"use client";

import { Check } from "lucide-react";
import { useSimulationStore } from "@/stores/simulation-store";

export function RouteDetails() {
  const { selectedPolicy, simulationResult } = useSimulationStore();
  const policy = selectedPolicy || simulationResult?.personalizedPoint;

  if (!policy) {
    return (
      <div className="rounded-xl border p-6 text-center text-muted-foreground">
        Click a policy point on the frontier to see details.
      </div>
    );
  }

  return (
    <div className="rounded-xl border p-6">
      <h3 className="mb-4 text-lg font-semibold">{policy.name}</h3>
      <dl className="grid grid-cols-2 gap-4">
        <DetailItem
          label="Screening Interval"
          value={
            policy.intervalMonths === 0
              ? "No screening"
              : `Every ${policy.intervalMonths} months`
          }
        />
        <DetailItem label="Primary Modality" value={policy.modality} />
        <DetailItem
          label="Supplemental"
          value={policy.supplementalModality || "None"}
        />
        <DetailItem
          label="Detection Rate"
          value={`${(policy.benefit * 100).toFixed(1)}%`}
        />
        <DetailItem
          label="False Positive Rate"
          value={`${(policy.harm * 100).toFixed(1)}%`}
        />
        <DetailItem
          label="Pareto Optimal"
          value={policy.isPareto ? <span className="flex items-center gap-1">Yes <Check className="h-3 w-3" /></span> : "No (dominated)"}
        />
      </dl>
    </div>
  );
}

function DetailItem({ label, value }: { label: string; value: React.ReactNode }) {
  return (
    <div>
      <dt className="text-sm text-muted-foreground">{label}</dt>
      <dd className="font-medium capitalize">{value}</dd>
    </div>
  );
}
