// made by murari ambati
import { create } from "zustand";
import type { SimulationResult, PolicyPoint } from "@/types/simulation";

interface SimulationState {
  isRunning: boolean;
  progress: number;
  simulationResult: SimulationResult | null;
  selectedPolicy: PolicyPoint | null;
  frontierPoints: PolicyPoint[];
  startSimulation: () => void;
  setProgress: (progress: number) => void;
  setResult: (result: SimulationResult) => void;
  selectPolicy: (policy: PolicyPoint | null) => void;
  setFrontierPoints: (points: PolicyPoint[]) => void;
  reset: () => void;
}

export const useSimulationStore = create<SimulationState>((set) => ({
  isRunning: false,
  progress: 0,
  simulationResult: null,
  selectedPolicy: null,
  frontierPoints: [],
  startSimulation: () => set({ isRunning: true, progress: 0 }),
  setProgress: (progress) => set({ progress }),
  setResult: (result) => set({ simulationResult: result, isRunning: false, progress: 100 }),
  selectPolicy: (policy) => set({ selectedPolicy: policy }),
  setFrontierPoints: (points) => set({ frontierPoints: points }),
  reset: () =>
    set({
      isRunning: false,
      progress: 0,
      simulationResult: null,
      selectedPolicy: null,
      frontierPoints: [],
    }),
}));
