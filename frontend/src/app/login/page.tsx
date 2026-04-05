// made by murari ambati
"use client";

import { useState } from "react";
import { useRouter } from "next/navigation";
import { useAuthStore, type UserRole } from "@/stores/auth-store";
import { Activity, Eye, EyeOff, AlertCircle, Shield, Stethoscope, User, FlaskConical } from "lucide-react";

const ROLE_INFO: Record<UserRole, { label: string; icon: React.ReactNode; color: string; email: string; password: string }> = {
  clinician: { label: "Clinician", icon: <Stethoscope className="h-4 w-4" />, color: "bg-blue-50 border-blue-200 text-blue-700", email: "maria.chen@duke.edu", password: "screen2026" },
  patient: { label: "Patient", icon: <User className="h-4 w-4" />, color: "bg-emerald-50 border-emerald-200 text-emerald-700", email: "patient@screenroute.org", password: "myhealth2026" },
  admin: { label: "Administrator", icon: <Shield className="h-4 w-4" />, color: "bg-amber-50 border-amber-200 text-amber-700", email: "admin@screenroute.org", password: "admin2026" },
  researcher: { label: "Researcher", icon: <FlaskConical className="h-4 w-4" />, color: "bg-violet-50 border-violet-200 text-violet-700", email: "research@duke.edu", password: "research2026" },
};

export default function LoginPage() {
  const router = useRouter();
  const login = useAuthStore((s) => s.login);
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [showPassword, setShowPassword] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [loading, setLoading] = useState(false);

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setError(null);
    setLoading(true);
    await new Promise((r) => setTimeout(r, 800));
    const result = login(email, password);
    if (result.success) {
      router.push("/dashboard");
    } else {
      setError(result.error || "Authentication failed");
    }
    setLoading(false);
  };

  const quickLogin = (role: UserRole) => {
    const info = ROLE_INFO[role];
    setEmail(info.email);
    setPassword(info.password);
    setError(null);
  };

  return (
    <div className="min-h-screen flex">
      {/* Left panel — branding */}
      <div className="hidden lg:flex lg:w-1/2 bg-gradient-to-br from-slate-900 via-slate-800 to-slate-900 text-white flex-col justify-between p-12">
        <div>
          <div className="flex items-center gap-3 mb-2">
            <Activity className="h-8 w-8 text-blue-400" />
            <span className="text-2xl font-bold">Screen<span className="text-blue-400">Route</span></span>
          </div>
          <p className="text-sm text-slate-400">Clinical Breast Cancer Screening Platform</p>
        </div>

        <div>
          <h2 className="text-3xl font-bold leading-tight mb-4">Personalized Screening<br />Policy Simulator</h2>
          <p className="text-slate-300 text-lg max-w-md">
            Evidence-based breast cancer screening optimization using CISNET micro-simulation, 
            multi-model risk assessment, and Pareto-optimal policy frontiers.
          </p>
        </div>

        <div className="text-xs text-slate-500">
          <p>Research Prototype — Not FDA-approved. For educational and research use only.</p>
          <p className="mt-1">MIT License &copy; 2026 ScreenRoute</p>
        </div>
      </div>

      {/* Right panel — login form */}
      <div className="flex-1 flex items-center justify-center p-8 bg-gray-50">
        <div className="w-full max-w-md">
          <div className="lg:hidden flex items-center gap-2 mb-8 justify-center">
            <Activity className="h-6 w-6 text-primary" />
            <span className="text-xl font-bold">Screen<span className="text-primary">Route</span></span>
          </div>

          <div className="bg-white rounded-2xl shadow-sm border border-gray-200 p-8">
            <h1 className="text-2xl font-bold mb-1">Sign In</h1>
            <p className="text-sm text-gray-500 mb-6">Enter your credentials to access the platform</p>

            <form onSubmit={handleSubmit} className="space-y-4">
              <div>
                <label className="text-sm font-medium text-gray-700 mb-1 block">Email Address</label>
                <input
                  type="email"
                  value={email}
                  onChange={(e) => { setEmail(e.target.value); setError(null); }}
                  placeholder="you@institution.edu"
                  required
                  autoComplete="email"
                  className="w-full px-4 py-2.5 rounded-lg border border-gray-200 bg-gray-50 text-sm focus:outline-none focus:ring-2 focus:ring-primary/30 focus:border-primary transition-colors"
                />
              </div>

              <div>
                <label className="text-sm font-medium text-gray-700 mb-1 block">Password</label>
                <div className="relative">
                  <input
                    type={showPassword ? "text" : "password"}
                    value={password}
                    onChange={(e) => { setPassword(e.target.value); setError(null); }}
                    placeholder="••••••••"
                    required
                    autoComplete="current-password"
                    className="w-full px-4 py-2.5 rounded-lg border border-gray-200 bg-gray-50 text-sm focus:outline-none focus:ring-2 focus:ring-primary/30 focus:border-primary transition-colors pr-10"
                  />
                  <button
                    type="button"
                    onClick={() => setShowPassword(!showPassword)}
                    className="absolute right-3 top-1/2 -translate-y-1/2 text-gray-400 hover:text-gray-600"
                  >
                    {showPassword ? <EyeOff className="h-4 w-4" /> : <Eye className="h-4 w-4" />}
                  </button>
                </div>
              </div>

              {error && (
                <div className="flex items-center gap-2 p-3 rounded-lg bg-red-50 border border-red-200 text-red-700 text-sm">
                  <AlertCircle className="h-4 w-4 flex-shrink-0" />
                  {error}
                </div>
              )}

              <button
                type="submit"
                disabled={loading}
                className="w-full py-2.5 rounded-lg bg-primary text-primary-foreground font-medium text-sm hover:bg-primary/90 transition-colors disabled:opacity-60 flex items-center justify-center gap-2"
              >
                {loading ? (
                  <>
                    <div className="h-4 w-4 border-2 border-white/30 border-t-white rounded-full animate-spin" />
                    Authenticating...
                  </>
                ) : (
                  "Sign In"
                )}
              </button>
            </form>

            <div className="mt-6 pt-6 border-t border-gray-100">
              <p className="text-xs text-gray-500 mb-3 text-center">Quick access — demo accounts</p>
              <div className="grid grid-cols-2 gap-2">
                {(Object.keys(ROLE_INFO) as UserRole[]).map((role) => {
                  const info = ROLE_INFO[role];
                  return (
                    <button
                      key={role}
                      onClick={() => quickLogin(role)}
                      className={`flex items-center gap-2 px-3 py-2 rounded-lg border text-xs font-medium transition-colors hover:shadow-sm ${info.color}`}
                    >
                      {info.icon}
                      {info.label}
                    </button>
                  );
                })}
              </div>
            </div>
          </div>

          <div className="mt-4 text-center">
            <p className="text-xs text-gray-400">
              Protected by end-to-end encryption
            </p>
          </div>
        </div>
      </div>
    </div>
  );
}
