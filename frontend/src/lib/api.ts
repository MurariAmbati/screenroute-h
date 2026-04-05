// made by murari ambati
import axios from "axios";

const API_BASE_URL = process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000";

export const api = axios.create({
  baseURL: `${API_BASE_URL}/api/v1`,
  headers: { "Content-Type": "application/json" },
  timeout: 30000,
});

// Request interceptor for auth tokens (SMART on FHIR)
api.interceptors.request.use((config) => {
  if (typeof window !== "undefined") {
    const token = sessionStorage.getItem("smart_access_token");
    if (token) {
      config.headers.Authorization = `Bearer ${token}`;
    }
  }
  return config;
});

// API functions
export async function computeRisk(patientData: Record<string, unknown>) {
  const { data } = await api.post("/risk/compute", patientData);
  return data;
}

export async function runSimulation(params: {
  patientId: string;
  numTrajectories?: number;
  horizonYears?: number;
}) {
  const { data } = await api.post("/simulation/run", params);
  return data;
}

export async function getGuidelineComparison(patientId: string) {
  const { data } = await api.get(`/guidelines/compare/${patientId}`);
  return data;
}

export async function getPopulationData(filters: Record<string, unknown>) {
  const { data } = await api.post("/population/query", filters);
  return data;
}

export async function getDicomStudies(patientId: string) {
  const { data } = await api.get(`/imaging/studies/${patientId}`);
  return data;
}

export async function getAiOverlay(seriesUid: string) {
  const { data } = await api.get(`/imaging/ai-overlay/${seriesUid}`);
  return data;
}

export async function getCausalGraph(patientId: string) {
  const { data } = await api.get(`/causal/dag/${patientId}`);
  return data;
}

export async function simulateIntervention(params: {
  patientId: string;
  intervention: string;
  value: unknown;
}) {
  const { data } = await api.post("/causal/intervene", params);
  return data;
}

export async function getClinicalReasoning(patientId: string) {
  const { data } = await api.get(`/nlp/reasoning/${patientId}`);
  return data;
}

export async function getValueOfInformation(patientId: string) {
  const { data } = await api.get(`/simulation/voi/${patientId}`);
  return data;
}
