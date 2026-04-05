// made by murari ambati
export interface SimulationResult {
  simulationId: string;
  patientId: string;
  numTrajectories: number;
  horizonYears: number;
  meanReward: number;
  cancerDetectionRate: number;
  meanFalsePositives: number;
  meanScreens: number;
  intervalCancerRate: number;
  overdiagnosisRate: number;
  qalyGain: number;
  costEffectivenessRatio: number;
  frontierPoints: PolicyPoint[];
  guidelinePoints: PolicyPoint[];
  personalizedPoint: PolicyPoint;
  trajectories: TrajectorySnapshot[];
}

export interface PolicyPoint {
  name: string;
  benefit: number;
  harm: number;
  isPareto: boolean;
  isPolicyRecommendation: boolean;
  intervalMonths: number;
  modality: string;
  supplementalModality: string | null;
  metadata: Record<string, number>;
}

export interface TrajectorySnapshot {
  trajectoryId: number;
  events: TrajectoryEvent[];
  totalReward: number;
  cancerDetected: boolean;
  cancerYear: number | null;
}

export interface TrajectoryEvent {
  year: number;
  action: string;
  observation: string;
  reward: number;
  beliefCancerProb: number;
}

export interface ValueOfInformationResult {
  patientId: string;
  evpi: number;
  testEvsi: Record<string, number>;
  recommendedTest: string | null;
  uncertaintyReduction: Record<string, number>;
  currentEntropy: number;
  optimalActionConfidence: number;
}
