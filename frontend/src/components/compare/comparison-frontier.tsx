// made by murari ambati
"use client";

import { RouteFrontierChart } from "@/components/routes/route-frontier-chart";
import { useSimulationStore } from "@/stores/simulation-store";

export function ComparisonFrontier() {
  const { simulationResult, isRunning } = useSimulationStore();

  return (
    <RouteFrontierChart
      simulationResult={simulationResult}
      isRunning={isRunning}
    />
  );
}
