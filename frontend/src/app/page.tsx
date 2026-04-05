// made by murari ambati
"use client";

import { useEffect } from "react";
import { useRouter } from "next/navigation";
import Link from "next/link";
import { useAuthStore } from "@/stores/auth-store";
import {
  ArrowRight, Activity, Shield, Brain, BarChart3,
  Stethoscope, Users, Lock, CheckCircle2,
} from "lucide-react";

export default function LandingPage() {
  const router = useRouter();
  const isAuthenticated = useAuthStore((s) => s.isAuthenticated);

  useEffect(() => {
    if (isAuthenticated) {
      router.replace("/dashboard");
    }
  }, [isAuthenticated, router]);

  if (isAuthenticated) return null;

  return (
    <div className="min-h-screen bg-white">
      {/* Nav */}
      <header className="fixed top-0 w-full z-50 bg-white/95 backdrop-blur shadow-sm border-b border-gray-100">
        <div className="container mx-auto flex items-center justify-between h-16 px-6">
          <div className="flex items-center gap-2">
            <Activity className="h-5 w-5 text-primary" />
            <span className="font-bold text-sm">Screen<span className="text-primary">Route</span></span>
          </div>
          <Link
            href="/login"
            className="inline-flex items-center gap-2 rounded-lg bg-primary px-5 py-2.5 text-sm font-medium text-primary-foreground hover:bg-primary/90 transition-colors"
          >
            Sign In <ArrowRight className="h-4 w-4" />
          </Link>
        </div>
      </header>

      {/* Hero */}
      <section className="pt-36 pb-24 px-6">
        <div className="container mx-auto max-w-4xl text-center">
          <h1 className="text-5xl md:text-6xl font-bold tracking-tight mb-6 leading-[1.1]">
            Personalized Breast Cancer<br />
            <span className="text-primary">Screening Simulator</span>
          </h1>
          <p className="text-lg text-gray-500 max-w-2xl mx-auto mb-10">
            Evidence-based breast cancer screening optimization using CISNET micro-simulation,
            multi-model risk assessment, and Pareto-optimal policy frontiers.
          </p>
          <div className="flex justify-center gap-4">
            <Link
              href="/login"
              className="group inline-flex items-center gap-2 rounded-xl bg-primary px-8 py-4 text-base font-semibold text-primary-foreground hover:bg-primary/90 transition-colors"
            >
              Get Started <ArrowRight className="h-5 w-5 group-hover:translate-x-1 transition-transform" />
            </Link>
            <Link
              href="/login"
              className="inline-flex items-center gap-2 rounded-xl border-2 border-gray-200 px-8 py-4 text-base font-semibold hover:border-primary/30 hover:bg-primary/5 transition-colors"
            >
              <Stethoscope className="h-5 w-5 text-primary" /> Clinician Access
            </Link>
          </div>
        </div>
      </section>

      {/* Features */}
      <section className="py-24 border-t border-gray-100">
        <div className="container mx-auto px-6">
          <div className="text-center mb-16">
            <h2 className="text-3xl font-bold mb-3">Comprehensive Screening Platform</h2>
            <p className="text-gray-500 max-w-lg mx-auto">36+ clinical modules spanning risk assessment, policy simulation, imaging analysis, and population health.</p>
          </div>
          <div className="grid md:grid-cols-3 gap-8 max-w-5xl mx-auto">
            <FeatureBlock
              icon={<Shield className="h-7 w-7 text-emerald-600" />}
              title="Multi-Model Risk Assessment"
              items={["Gail, Tyrer-Cuzick, BCSC ensemble", "BRCA1/2, PALB2, CHEK2 panels", "Conformal prediction intervals"]}
            />
            <FeatureBlock
              icon={<Brain className="h-7 w-7 text-violet-600" />}
              title="Digital Twin Simulation"
              items={["CISNET micro-simulation engine", "10-year screening trajectories", "Pareto-optimal policy frontiers"]}
            />
            <FeatureBlock
              icon={<BarChart3 className="h-7 w-7 text-blue-600" />}
              title="Population Intelligence"
              items={["County-level choropleth mapping", "Racial/ethnic disparity analysis", "OMOP CDM data explorer"]}
            />
          </div>
        </div>
      </section>

      {/* Roles */}
      <section className="py-24 bg-gray-50 border-t border-gray-100">
        <div className="container mx-auto px-6">
          <div className="text-center mb-16">
            <h2 className="text-3xl font-bold mb-3">Built for Every Stakeholder</h2>
            <p className="text-gray-500">Role-based access with tailored dashboards and workflows.</p>
          </div>
          <div className="grid md:grid-cols-4 gap-6 max-w-5xl mx-auto">
            {[
              { icon: <Users className="h-6 w-6 text-emerald-600" />, role: "Patients", desc: "Personalized risk profiles, screening routes, and document vault" },
              { icon: <Stethoscope className="h-6 w-6 text-blue-600" />, role: "Clinicians", desc: "DICOM viewer, AI-assisted reads, and clinical decision support" },
              { icon: <Lock className="h-6 w-6 text-amber-600" />, role: "Administrators", desc: "Audit trails, workflow dashboards, and compliance monitoring" },
              { icon: <Brain className="h-6 w-6 text-violet-600" />, role: "Researchers", desc: "Cohort builder, OMOP explorer, and population analytics" },
            ].map((r) => (
              <div key={r.role} className="p-6 bg-white rounded-2xl border border-gray-200 text-center hover:shadow-md transition-shadow">
                <div className="flex justify-center mb-4">{r.icon}</div>
                <h3 className="text-sm font-bold mb-2">{r.role}</h3>
                <p className="text-xs text-gray-500 leading-relaxed">{r.desc}</p>
              </div>
            ))}
          </div>
        </div>
      </section>

      {/* CTA */}
      <section className="py-24 bg-slate-900 text-white">
        <div className="container mx-auto px-6 text-center">
          <h2 className="text-3xl md:text-4xl font-bold mb-4">Ready to explore personalized screening?</h2>
          <p className="text-slate-300 mb-10 max-w-md mx-auto">
            Sign in with a demo account to experience the full platform — no registration required.
          </p>
          <Link
            href="/login"
            className="group inline-flex items-center gap-2 rounded-xl bg-white text-slate-900 px-8 py-4 font-semibold hover:bg-gray-100 transition-colors"
          >
            Sign In to Platform <ArrowRight className="h-5 w-5 group-hover:translate-x-1 transition-transform" />
          </Link>
        </div>
      </section>

      {/* Footer */}
      <footer className="border-t border-gray-100 py-8">
        <div className="container mx-auto px-6 flex flex-col md:flex-row items-center justify-between gap-4">
          <div className="flex items-center gap-2">
            <Activity className="h-4 w-4 text-primary" />
            <span className="text-sm font-semibold">Screen<span className="text-primary">Route</span></span>
          </div>
          <p className="text-xs text-gray-400">
            Research Prototype — Not FDA-approved. For educational and research use only. MIT License &copy; 2026
          </p>
        </div>
      </footer>
    </div>
  );
}

function FeatureBlock({ icon, title, items }: { icon: React.ReactNode; title: string; items: string[] }) {
  return (
    <div className="p-8 bg-white rounded-2xl border border-gray-200 hover:shadow-md transition-shadow">
      <div className="mb-4">{icon}</div>
      <h3 className="font-bold mb-4">{title}</h3>
      <ul className="space-y-2">
        {items.map((item) => (
          <li key={item} className="flex items-start gap-2 text-sm text-gray-500">
            <CheckCircle2 className="h-4 w-4 text-green-500 mt-0.5 flex-shrink-0" />
            {item}
          </li>
        ))}
      </ul>
    </div>
  );
}
