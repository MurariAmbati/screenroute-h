// made by murari ambati
import { create } from "zustand";

/* ── Types ── */

export interface FamilyMember {
  relation: string;
  cancer: boolean;
  cancerType?: string;
  ageAtDiagnosis?: number;
  bilateral?: boolean;
}

export interface ScreeningEvent {
  id: string;
  date: string;
  type: "mammogram" | "mri" | "ultrasound" | "biopsy" | "genetic_test" | "clinical_exam";
  result: "normal" | "abnormal" | "benign" | "malignant" | "pending";
  biRads?: string;
  facility?: string;
  notes?: string;
}

export interface Intervention {
  id: string;
  name: string;
  active: boolean;
  startDate?: string;
}

export interface ProfileData {
  /* demographics */
  age: number;
  race: string;
  ethnicity: string;
  bmi: number;

  /* reproductive */
  ageAtMenarche: number;
  ageAtFirstBirth: number | null;
  numBirths: number;
  menopausalStatus: "pre" | "peri" | "post";
  hrtUse: boolean;
  hrtYears: number;

  /* breast */
  breastDensity: "a" | "b" | "c" | "d";
  priorBiopsies: number;
  atypicalHyperplasia: boolean;
  lcis: boolean;

  /* genetic */
  brca1: boolean;
  brca2: boolean;
  palb2: boolean;
  chek2: boolean;
  atm: boolean;
  geneticTestingDone: boolean;

  /* family */
  familyMembers: FamilyMember[];

  /* lifestyle */
  alcoholDrinksPerWeek: number;
  exerciseHoursPerWeek: number;
  smokingStatus: "never" | "former" | "current";
}

export interface ScreeningProfileState {
  /* profile */
  profile: ProfileData;
  profileComplete: boolean;
  completedSteps: number[];
  setProfileField: <K extends keyof ProfileData>(key: K, value: ProfileData[K]) => void;
  setProfile: (p: Partial<ProfileData>) => void;
  markStepComplete: (step: number) => void;

  /* screening events */
  screeningEvents: ScreeningEvent[];
  addScreeningEvent: (event: ScreeningEvent) => void;
  removeScreeningEvent: (id: string) => void;

  /* interventions */
  interventions: Intervention[];
  toggleIntervention: (id: string) => void;
  addIntervention: (intervention: Intervention) => void;

  /* milestones & engagement */
  xp: number;
  level: number;
  badges: string[];
  addXp: (amount: number, badge?: string) => void;

  /* computed */
  getAdherenceScore: () => number;
  getProfileCompleteness: () => number;
  getCompositeRiskScore: () => number;

  /* persist */
  hydrate: () => void;
}

const DEFAULT_PROFILE: ProfileData = {
  age: 45,
  race: "white",
  ethnicity: "non-hispanic",
  bmi: 25.0,
  ageAtMenarche: 12,
  ageAtFirstBirth: 28,
  numBirths: 2,
  menopausalStatus: "pre",
  hrtUse: false,
  hrtYears: 0,
  breastDensity: "b",
  priorBiopsies: 0,
  atypicalHyperplasia: false,
  lcis: false,
  brca1: false,
  brca2: false,
  palb2: false,
  chek2: false,
  atm: false,
  geneticTestingDone: false,
  familyMembers: [],
  alcoholDrinksPerWeek: 2,
  exerciseHoursPerWeek: 3,
  smokingStatus: "never",
};

const DEFAULT_INTERVENTIONS: Intervention[] = [
  { id: "tamoxifen", name: "Tamoxifen (5yr)", active: false },
  { id: "raloxifene", name: "Raloxifene (5yr)", active: false },
  { id: "aromatase", name: "Aromatase Inhibitor", active: false },
  { id: "risk_mastectomy", name: "Risk-Reducing Mastectomy", active: false },
  { id: "oophorectomy", name: "Risk-Reducing Oophorectomy", active: false },
  { id: "mri_screening", name: "Annual MRI Screening", active: false },
  { id: "lifestyle", name: "Lifestyle Modification", active: false },
];

const LEVEL_THRESHOLDS = [0, 100, 300, 600, 1000, 1500, 2200, 3000, 4000, 5500];

function computeLevel(xp: number): number {
  for (let i = LEVEL_THRESHOLDS.length - 1; i >= 0; i--) {
    if (xp >= LEVEL_THRESHOLDS[i]) return i + 1;
  }
  return 1;
}

const STORAGE_KEY = "sr_screening_profile";

function persist(state: Partial<ScreeningProfileState>) {
  if (typeof window === "undefined") return;
  try {
    const data = {
      profile: state.profile,
      completedSteps: state.completedSteps,
      screeningEvents: state.screeningEvents,
      interventions: state.interventions,
      xp: state.xp,
      badges: state.badges,
    };
    localStorage.setItem(STORAGE_KEY, JSON.stringify(data));
  } catch { /* quota */ }
}

export const useScreeningProfileStore = create<ScreeningProfileState>((set, get) => ({
  profile: { ...DEFAULT_PROFILE },
  profileComplete: false,
  completedSteps: [],
  screeningEvents: [],
  interventions: DEFAULT_INTERVENTIONS.map((i) => ({ ...i })),
  xp: 0,
  level: 1,
  badges: [],

  setProfileField: (key, value) => {
    set((s) => {
      const newProfile = { ...s.profile, [key]: value };
      const next = { ...s, profile: newProfile };
      persist(next);
      return { profile: newProfile };
    });
  },

  setProfile: (partial) => {
    set((s) => {
      const newProfile = { ...s.profile, ...partial };
      const next = { ...s, profile: newProfile };
      persist(next);
      return { profile: newProfile };
    });
  },

  markStepComplete: (step) => {
    set((s) => {
      if (s.completedSteps.includes(step)) return s;
      const completedSteps = [...s.completedSteps, step];
      const xp = s.xp + 50;
      const level = computeLevel(xp);
      const badges = [...s.badges];
      if (completedSteps.length === 6 && !badges.includes("profile_complete")) {
        badges.push("profile_complete");
      }
      const next = { ...s, completedSteps, xp, level, badges, profileComplete: completedSteps.length >= 6 };
      persist(next);
      return { completedSteps, xp, level, badges, profileComplete: completedSteps.length >= 6 };
    });
  },

  addScreeningEvent: (event) => {
    set((s) => {
      const screeningEvents = [...s.screeningEvents, event];
      const xp = s.xp + 30;
      const level = computeLevel(xp);
      const badges = [...s.badges];
      if (screeningEvents.length === 1 && !badges.includes("first_screening")) {
        badges.push("first_screening");
      }
      if (screeningEvents.length >= 5 && !badges.includes("screening_veteran")) {
        badges.push("screening_veteran");
      }
      const next = { ...s, screeningEvents, xp, level, badges };
      persist(next);
      return { screeningEvents, xp, level, badges };
    });
  },

  removeScreeningEvent: (id) => {
    set((s) => {
      const screeningEvents = s.screeningEvents.filter((e) => e.id !== id);
      persist({ ...s, screeningEvents });
      return { screeningEvents };
    });
  },

  toggleIntervention: (id) => {
    set((s) => {
      const interventions = s.interventions.map((i) =>
        i.id === id ? { ...i, active: !i.active } : i
      );
      let xp = s.xp;
      const badges = [...s.badges];
      const wasActivated = interventions.find((i) => i.id === id)?.active;
      if (wasActivated) {
        xp += 25;
        if (!badges.includes("intervention_explorer")) badges.push("intervention_explorer");
      }
      const level = computeLevel(xp);
      persist({ ...s, interventions, xp, badges });
      return { interventions, xp, level, badges };
    });
  },

  addIntervention: (intervention) => {
    set((s) => {
      const interventions = [...s.interventions, intervention];
      persist({ ...s, interventions });
      return { interventions };
    });
  },

  addXp: (amount, badge) => {
    set((s) => {
      const xp = s.xp + amount;
      const level = computeLevel(xp);
      const badges = badge && !s.badges.includes(badge) ? [...s.badges, badge] : s.badges;
      persist({ ...s, xp, badges });
      return { xp, level, badges };
    });
  },

  getAdherenceScore: () => {
    const { screeningEvents, profile } = get();
    if (screeningEvents.length === 0) return 0;
    // Simple adherence: screens per year relative to recommended
    const recommended = profile.breastDensity === "d" || profile.breastDensity === "c" ? 1 : 1;
    const years = Math.max(1, (Date.now() - new Date(screeningEvents[0]?.date || Date.now()).getTime()) / (365.25 * 24 * 3600 * 1000));
    const actual = screeningEvents.filter((e) => e.type === "mammogram" || e.type === "mri").length;
    return Math.min(100, Math.round((actual / (recommended * years)) * 100));
  },

  getProfileCompleteness: () => {
    const { completedSteps } = get();
    return Math.round((completedSteps.length / 6) * 100);
  },

  getCompositeRiskScore: () => {
    const { profile } = get();
    let score = 0;
    // Age contribution
    if (profile.age >= 50) score += 15;
    else if (profile.age >= 40) score += 8;
    // Density
    if (profile.breastDensity === "d") score += 20;
    else if (profile.breastDensity === "c") score += 12;
    else if (profile.breastDensity === "b") score += 5;
    // Genetics
    if (profile.brca1) score += 35;
    if (profile.brca2) score += 25;
    if (profile.palb2) score += 15;
    if (profile.chek2) score += 10;
    if (profile.atm) score += 8;
    // Family
    const fhCancers = profile.familyMembers.filter((f) => f.cancer).length;
    score += Math.min(20, fhCancers * 7);
    // Clinical
    if (profile.atypicalHyperplasia) score += 12;
    if (profile.lcis) score += 10;
    score += Math.min(8, profile.priorBiopsies * 3);
    // HRT
    if (profile.hrtUse) score += 5 + Math.min(5, profile.hrtYears);
    // Lifestyle
    score += Math.min(5, Math.max(0, profile.alcoholDrinksPerWeek - 3));
    // BMI
    if (profile.bmi > 30) score += 5;
    else if (profile.bmi > 25) score += 2;
    // Cap
    return Math.min(100, Math.max(0, score));
  },

  hydrate: () => {
    if (typeof window === "undefined") return;
    try {
      const raw = localStorage.getItem(STORAGE_KEY);
      if (!raw) return;
      const data = JSON.parse(raw);
      set({
        profile: { ...DEFAULT_PROFILE, ...data.profile },
        completedSteps: data.completedSteps || [],
        profileComplete: (data.completedSteps || []).length >= 6,
        screeningEvents: data.screeningEvents || [],
        interventions: data.interventions || DEFAULT_INTERVENTIONS.map((i) => ({ ...i })),
        xp: data.xp || 0,
        level: computeLevel(data.xp || 0),
        badges: data.badges || [],
      });
    } catch { /* corrupt storage */ }
  },
}));
