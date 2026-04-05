// made by murari ambati
export interface PatientProfile {
  patientId: string;
  age: number;
  sex: "female" | "male";
  raceEthnicity: string;
  bmi: number | null;
  familyHistoryFirstDegree: number;
  familyHistorySecondDegree: number;
  brca1Carrier: boolean | null;
  brca2Carrier: boolean | null;
  otherGeneticMutations: string[];
  priorBiopsies: number;
  atypicalHyperplasia: boolean;
  lobularCarcinomaInSitu: boolean;
  priorBreastCancer: boolean;
  priorRadiationTherapy: boolean;
  ageAtMenarche: number | null;
  ageAtFirstBirth: number | null;
  menopauseStatus: "pre" | "peri" | "post" | "unknown";
  hrtUse: boolean;
  hrtDurationYears: number;
  breastDensity: "a" | "b" | "c" | "d" | null;
}

export interface RiskAssessment {
  patientId: string;
  fiveYearRisk: number;
  tenYearRisk: number;
  lifetimeRisk: number;
  riskCategory: "average" | "intermediate" | "high" | "very_high";
  modelScores: {
    bcsc: number;
    gail: number;
    tyrerCuzick: number;
    ensemble: number;
  };
  conformalInterval: {
    lower: number;
    upper: number;
    confidence: number;
  };
  riskFactorContributions: RiskFactorContribution[];
}

export interface RiskFactorContribution {
  factor: string;
  label: string;
  contribution: number;
  direction: "increasing" | "decreasing" | "neutral";
}

export interface ScreeningEpisode {
  episodeId: string;
  examDate: string;
  modality: string;
  assessment: number;
  breastDensity: string | null;
  callback: boolean;
  biopsyPerformed: boolean;
  biopsyResult: string | null;
  cancerDetected: boolean;
}

export interface GuidelineRecommendation {
  guidelineName: string;
  guidelineOrg: string;
  recommendedModality: string;
  recommendedIntervalMonths: number;
  startAge: number;
  stopAge: number;
  supplementalScreening: string | null;
  riskCategory: string;
  evidenceLevel: string;
}
