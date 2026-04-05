// made by murari ambati
"use client";

import { useEffect, useState } from "react";
import { useRouter, usePathname } from "next/navigation";
import Link from "next/link";
import { useAuthStore, type UserRole } from "@/stores/auth-store";
import { cn } from "@/lib/utils";
import {
  Activity, LogOut, ChevronLeft, ChevronRight,
  Shield, Stethoscope, BarChart3, Users, Dna, FlaskConical,
  Brain, Scale, Settings, Bell, FileText, Layers, Workflow,
  Database, LineChart, Clock, Target, Lightbulb, Search,
  PlayCircle, Handshake, PenTool, Map, Sparkles,
  ClipboardList, Lock, ScrollText, Command, Radiation,
  Home, User, PanelLeft, Trophy, TrendingUp, CalendarCheck, UserCog,
  Bot,
} from "lucide-react";

interface NavItem {
  href: string;
  label: string;
  icon: React.ReactNode;
  section: string;
  roles?: UserRole[];
}

const NAV_ITEMS: NavItem[] = [
  // Dashboard
  { href: "/dashboard", label: "Dashboard", icon: <Home className="h-4 w-4" />, section: "Overview" },

  // AI Agent — flagship feature
  { href: "/agent", label: "AI Agent", icon: <Bot className="h-4 w-4" />, section: "Overview" },

  // Patient Tools
  { href: "/my-risk", label: "My Risk", icon: <Shield className="h-4 w-4" />, section: "Patient Tools" },
  { href: "/my-route", label: "My Route", icon: <Activity className="h-4 w-4" />, section: "Patient Tools" },
  { href: "/onboarding", label: "Onboarding", icon: <Sparkles className="h-4 w-4" />, section: "Patient Tools" },
  { href: "/shared-decision", label: "Shared Decision", icon: <Handshake className="h-4 w-4" />, section: "Patient Tools" },
  { href: "/patient-timeline", label: "Timeline", icon: <Clock className="h-4 w-4" />, section: "Patient Tools" },
  { href: "/genetic-risk", label: "Genetic Risk", icon: <Dna className="h-4 w-4" />, section: "Patient Tools" },
  { href: "/breast-model", label: "Breast Model", icon: <Layers className="h-4 w-4" />, section: "Patient Tools" },
  { href: "/notifications", label: "Notifications", icon: <Bell className="h-4 w-4" />, section: "Patient Tools" },

  // Clinical
  { href: "/clinician", label: "Clinical Dashboard", icon: <Stethoscope className="h-4 w-4" />, section: "Clinical", roles: ["clinician", "admin"] },
  { href: "/clinical-trials", label: "Clinical Trials", icon: <FlaskConical className="h-4 w-4" />, section: "Clinical", roles: ["clinician", "researcher", "admin"] },
  { href: "/explainability", label: "Explainability", icon: <Lightbulb className="h-4 w-4" />, section: "Clinical" },
  { href: "/collaborative-annotation", label: "Annotation", icon: <PenTool className="h-4 w-4" />, section: "Clinical", roles: ["clinician", "researcher", "admin"] },
  { href: "/workflow-dashboard", label: "Workflow", icon: <Workflow className="h-4 w-4" />, section: "Clinical", roles: ["clinician", "admin"] },
  { href: "/omop-explorer", label: "OMOP Explorer", icon: <Database className="h-4 w-4" />, section: "Clinical", roles: ["clinician", "researcher", "admin"] },
  { href: "/reports", label: "Reports", icon: <FileText className="h-4 w-4" />, section: "Clinical" },

  // Policy & Population
  { href: "/compare", label: "Compare Routes", icon: <BarChart3 className="h-4 w-4" />, section: "Policy" },
  { href: "/policy-dashboard", label: "Policy Simulator", icon: <PlayCircle className="h-4 w-4" />, section: "Policy" },
  { href: "/what-if", label: "What-If Explorer", icon: <Target className="h-4 w-4" />, section: "Policy" },
  { href: "/digital-twin", label: "Digital Twin", icon: <Brain className="h-4 w-4" />, section: "Policy" },
  { href: "/population", label: "Population", icon: <Map className="h-4 w-4" />, section: "Policy" },
  { href: "/pareto-explorer", label: "Pareto Explorer", icon: <LineChart className="h-4 w-4" />, section: "Policy" },
  { href: "/cohort-builder", label: "Cohort Builder", icon: <Search className="h-4 w-4" />, section: "Policy", roles: ["clinician", "researcher", "admin"] },
  { href: "/analytics", label: "Analytics", icon: <BarChart3 className="h-4 w-4" />, section: "Policy" },
  { href: "/equity-dashboard", label: "Equity Dashboard", icon: <Scale className="h-4 w-4" />, section: "Policy" },
  { href: "/equity", label: "Equity Analysis", icon: <Users className="h-4 w-4" />, section: "Policy" },

  // Quality of Life
  { href: "/surveys", label: "Surveys", icon: <ClipboardList className="h-4 w-4" />, section: "Tools" },
  { href: "/vault", label: "Document Vault", icon: <Lock className="h-4 w-4" />, section: "Tools" },
  { href: "/audit-log", label: "Audit Trail", icon: <ScrollText className="h-4 w-4" />, section: "Tools", roles: ["admin", "clinician"] },
  { href: "/quick-actions", label: "Quick Actions", icon: <Command className="h-4 w-4" />, section: "Tools" },
  { href: "/dose-tracker", label: "Dose Tracker", icon: <Radiation className="h-4 w-4" />, section: "Tools" },

  // Engagement
  { href: "/command-center", label: "Command Center", icon: <Trophy className="h-4 w-4" />, section: "Engagement" },
  { href: "/profile-builder", label: "Profile Builder", icon: <UserCog className="h-4 w-4" />, section: "Engagement" },
  { href: "/risk-trajectory", label: "Risk Trajectory", icon: <TrendingUp className="h-4 w-4" />, section: "Engagement" },
  { href: "/adherence", label: "Adherence Monitor", icon: <CalendarCheck className="h-4 w-4" />, section: "Engagement" },

  // Settings
  { href: "/settings", label: "Settings", icon: <Settings className="h-4 w-4" />, section: "System" },
];

const ROLE_BADGE: Record<UserRole, { label: string; color: string }> = {
  clinician: { label: "Clinician", color: "bg-blue-100 text-blue-700" },
  patient: { label: "Patient", color: "bg-emerald-100 text-emerald-700" },
  admin: { label: "Admin", color: "bg-amber-100 text-amber-700" },
  researcher: { label: "Researcher", color: "bg-violet-100 text-violet-700" },
};

export function AuthenticatedShell({ children }: { children: React.ReactNode }) {
  const router = useRouter();
  const pathname = usePathname();
  const { user, isAuthenticated, logout, sessionStart } = useAuthStore();
  const [collapsed, setCollapsed] = useState(false);
  const [mounted, setMounted] = useState(false);

  useEffect(() => { setMounted(true); }, []);

  useEffect(() => {
    if (mounted && !isAuthenticated) {
      router.replace("/login");
    }
  }, [mounted, isAuthenticated, router]);

  if (!mounted || !isAuthenticated || !user) {
    return (
      <div className="min-h-screen flex items-center justify-center bg-gray-50">
        <div className="flex items-center gap-3">
          <div className="h-5 w-5 border-2 border-primary/30 border-t-primary rounded-full animate-spin" />
          <span className="text-sm text-gray-500">Loading session...</span>
        </div>
      </div>
    );
  }

  const filteredNav = NAV_ITEMS.filter(
    (item) => !item.roles || item.roles.includes(user.role)
  );

  const sections = [...new Set(filteredNav.map((i) => i.section))];

  const sessionElapsed = sessionStart
    ? Math.floor((Date.now() - new Date(sessionStart).getTime()) / 60000)
    : 0;

  const handleLogout = () => {
    logout();
    router.replace("/login");
  };

  return (
    <div className="min-h-screen flex bg-gray-50">
      {/* Sidebar */}
      <aside
        className={cn(
          "fixed top-0 left-0 h-full bg-white border-r border-gray-200 flex flex-col z-40 transition-all duration-200",
          collapsed ? "w-16" : "w-60"
        )}
      >
        {/* Logo */}
        <div className="h-14 flex items-center px-4 border-b border-gray-100 flex-shrink-0">
          <Link href="/dashboard" className="flex items-center gap-2 overflow-hidden">
            <Activity className="h-5 w-5 text-primary flex-shrink-0" />
            {!collapsed && (
              <span className="text-sm font-bold whitespace-nowrap">
                Screen<span className="text-primary">Route</span>
              </span>
            )}
          </Link>
        </div>

        {/* Nav */}
        <nav className="flex-1 overflow-y-auto py-2 px-2">
          {sections.map((section) => (
            <div key={section} className="mb-2">
              {!collapsed && (
                <div className="px-2 py-1.5 text-[10px] font-semibold text-gray-400 uppercase tracking-wider">
                  {section}
                </div>
              )}
              {filteredNav
                .filter((item) => item.section === section)
                .map((item) => {
                  const isActive = pathname === item.href;
                  return (
                    <Link
                      key={item.href}
                      href={item.href}
                      title={collapsed ? item.label : undefined}
                      className={cn(
                        "flex items-center gap-2.5 px-2.5 py-1.5 rounded-lg text-xs font-medium transition-colors mb-0.5",
                        isActive
                          ? "bg-primary/10 text-primary"
                          : "text-gray-600 hover:bg-gray-100 hover:text-gray-900"
                      )}
                    >
                      <span className="flex-shrink-0">{item.icon}</span>
                      {!collapsed && <span className="truncate">{item.label}</span>}
                    </Link>
                  );
                })}
            </div>
          ))}
        </nav>

        {/* User card */}
        <div className="border-t border-gray-100 p-3 flex-shrink-0">
          {collapsed ? (
            <div className="flex flex-col items-center gap-2">
              <div className="h-8 w-8 rounded-full bg-primary/10 flex items-center justify-center text-xs font-bold text-primary">
                {user.firstName[0]}{user.lastName[0]}
              </div>
              <button onClick={handleLogout} title="Sign out" className="text-gray-400 hover:text-red-500 transition-colors">
                <LogOut className="h-4 w-4" />
              </button>
            </div>
          ) : (
            <div>
              <div className="flex items-center gap-2.5 mb-2">
                <div className="h-8 w-8 rounded-full bg-primary/10 flex items-center justify-center text-xs font-bold text-primary flex-shrink-0">
                  {user.firstName[0]}{user.lastName[0]}
                </div>
                <div className="min-w-0">
                  <div className="text-xs font-semibold truncate">{user.firstName} {user.lastName}</div>
                  <div className="text-[10px] text-gray-400 truncate">{user.email}</div>
                </div>
              </div>
              <div className="flex items-center justify-between">
                <span className={cn("text-[10px] px-1.5 py-0.5 rounded font-medium", ROLE_BADGE[user.role].color)}>
                  {ROLE_BADGE[user.role].label}
                </span>
                <button
                  onClick={handleLogout}
                  className="flex items-center gap-1 text-[10px] text-gray-400 hover:text-red-500 transition-colors"
                >
                  <LogOut className="h-3 w-3" /> Sign Out
                </button>
              </div>
            </div>
          )}
        </div>

        {/* Collapse toggle */}
        <button
          onClick={() => setCollapsed(!collapsed)}
          className="absolute -right-3 top-20 h-6 w-6 bg-white border border-gray-200 rounded-full flex items-center justify-center text-gray-400 hover:text-gray-600 shadow-sm z-50"
        >
          {collapsed ? <ChevronRight className="h-3 w-3" /> : <ChevronLeft className="h-3 w-3" />}
        </button>
      </aside>

      {/* Main */}
      <div className={cn("flex-1 flex flex-col transition-all duration-200", collapsed ? "ml-16" : "ml-60")}>
        {/* Top bar */}
        <header className="sticky top-0 z-30 h-14 bg-white/95 backdrop-blur border-b border-gray-200 flex items-center justify-between px-6">
          <div className="flex items-center gap-3">
            <button onClick={() => setCollapsed(!collapsed)} className="lg:hidden text-gray-500 hover:text-gray-700">
              <PanelLeft className="h-5 w-5" />
            </button>
            <div>
              <h2 className="text-sm font-semibold text-gray-800">
                {NAV_ITEMS.find((i) => i.href === pathname)?.label || "ScreenRoute"}
              </h2>
              <p className="text-[10px] text-gray-400">
                Session: {sessionElapsed}m &bull; {user.role === "clinician" ? `NPI ${user.npi}` : user.title}
              </p>
            </div>
          </div>

          <div className="flex items-center gap-4">
            <div className="flex items-center gap-1.5 text-[10px] text-gray-400">
              <div className="h-1.5 w-1.5 rounded-full bg-green-400 animate-pulse" />
              Secure Connection
            </div>
            <div className="h-4 w-px bg-gray-200" />
            <Link
              href="/notifications"
              className="relative text-gray-400 hover:text-gray-600 transition-colors"
            >
              <Bell className="h-4 w-4" />
              <span className="absolute -top-1 -right-1 h-2 w-2 rounded-full bg-red-500" />
            </Link>
            <Link href="/settings" className="text-gray-400 hover:text-gray-600 transition-colors">
              <Settings className="h-4 w-4" />
            </Link>
          </div>
        </header>

        {/* Page content */}
        <main className="flex-1">{children}</main>

        {/* Footer */}
        <footer className="border-t border-gray-100 py-3 px-6 flex items-center justify-between">
          <p className="text-[10px] text-gray-400">
            ScreenRoute v0.1.0 — Research prototype. Not FDA-approved.
          </p>
          <p className="text-[10px] text-gray-400">
            HIPAA Compliant &bull; 256-bit AES Encrypted &bull; MIT License &copy; 2026
          </p>
        </footer>
      </div>
    </div>
  );
}
