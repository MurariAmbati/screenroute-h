// made by murari ambati
import { create } from "zustand";

export type UserRole = "patient" | "clinician" | "admin" | "researcher";

export interface AuthUser {
  id: string;
  email: string;
  firstName: string;
  lastName: string;
  role: UserRole;
  title?: string;
  department?: string;
  avatar?: string;
  npi?: string;
  lastLogin: string;
}

interface AuthState {
  user: AuthUser | null;
  isAuthenticated: boolean;
  sessionStart: string | null;
  login: (email: string, password: string) => { success: boolean; error?: string };
  logout: () => void;
}

// Emulated credential store — maps email to user profiles
const DEMO_USERS: Record<string, { password: string; user: AuthUser }> = {
  "maria.chen@duke.edu": {
    password: "screen2026",
    user: {
      id: "USR-001",
      email: "maria.chen@duke.edu",
      firstName: "Maria",
      lastName: "Chen",
      role: "clinician",
      title: "MD, FSBI — Breast Imaging Radiologist",
      department: "Duke Breast Imaging Center",
      npi: "1234567890",
      lastLogin: "2026-03-21T14:32:00Z",
    },
  },
  "patient@screenroute.org": {
    password: "myhealth2026",
    user: {
      id: "PAT-4821",
      email: "patient@screenroute.org",
      firstName: "Sarah",
      lastName: "Williams",
      role: "patient",
      title: "Patient",
      lastLogin: "2026-03-20T09:15:00Z",
    },
  },
  "admin@screenroute.org": {
    password: "admin2026",
    user: {
      id: "ADM-001",
      email: "admin@screenroute.org",
      firstName: "James",
      lastName: "Park",
      role: "admin",
      title: "System Administrator",
      department: "Health IT",
      lastLogin: "2026-03-22T08:00:00Z",
    },
  },
  "research@duke.edu": {
    password: "research2026",
    user: {
      id: "RES-042",
      email: "research@duke.edu",
      firstName: "Priya",
      lastName: "Sharma",
      role: "researcher",
      title: "PhD — Cancer Epidemiology",
      department: "Mazurowski Lab, Duke CS",
      lastLogin: "2026-03-19T16:45:00Z",
    },
  },
};

export const useAuthStore = create<AuthState>((set) => {
  // Hydrate from sessionStorage on init
  let initialUser: AuthUser | null = null;
  let initialSession: string | null = null;
  if (typeof window !== "undefined") {
    try {
      const stored = sessionStorage.getItem("sr_auth");
      if (stored) {
        const parsed = JSON.parse(stored);
        initialUser = parsed.user;
        initialSession = parsed.sessionStart;
      }
    } catch {
      // ignore
    }
  }

  return {
    user: initialUser,
    isAuthenticated: !!initialUser,
    sessionStart: initialSession,
    login: (email: string, password: string) => {
      const lower = email.toLowerCase().trim();
      const entry = DEMO_USERS[lower];
      if (!entry) {
        return { success: false, error: "No account found with this email" };
      }
      if (entry.password !== password) {
        return { success: false, error: "Invalid password" };
      }
      const now = new Date().toISOString();
      const user = { ...entry.user, lastLogin: now };
      const sessionStart = now;
      if (typeof window !== "undefined") {
        sessionStorage.setItem("sr_auth", JSON.stringify({ user, sessionStart }));
      }
      set({ user, isAuthenticated: true, sessionStart });
      return { success: true };
    },
    logout: () => {
      if (typeof window !== "undefined") {
        sessionStorage.removeItem("sr_auth");
      }
      set({ user: null, isAuthenticated: false, sessionStart: null });
    },
  };
});
