// made by murari ambati
import { create } from "zustand";
import type { RiskAssessment, PatientProfile } from "@/types/clinical";

interface PatientState {
  profile: PatientProfile | null;
  riskAssessment: RiskAssessment | null;
  setProfile: (profile: PatientProfile) => void;
  setRiskAssessment: (assessment: RiskAssessment) => void;
  reset: () => void;
}

export const usePatientStore = create<PatientState>((set) => ({
  profile: null,
  riskAssessment: null,
  setProfile: (profile) => set({ profile }),
  setRiskAssessment: (assessment) => set({ riskAssessment: assessment }),
  reset: () => set({ profile: null, riskAssessment: null }),
}));
