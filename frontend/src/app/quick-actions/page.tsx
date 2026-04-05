// made by murari ambati
"use client";

import { useState, useMemo, useEffect, useCallback, useRef } from "react";
import { useRouter } from "next/navigation";
import {
  Command, Search, ArrowRight, Clock, Star, Shield, Activity, Dna,
  BarChart3, Stethoscope, Brain, Settings, Bell, FileText, Layers,
  Workflow, Database, LineChart, Users, Lightbulb, FlaskConical,
  Scale, PenTool, Map, Target, Sparkles, Handshake, PlayCircle,
  ClipboardList, Lock, ScrollText, Radiation, X, Hash, Zap,
} from "lucide-react";

interface QuickAction {
  id: string;
  label: string;
  description: string;
  category: "navigate" | "action" | "recent" | "favorite";
  href?: string;
  icon: React.ReactNode;
  shortcut?: string;
  keywords: string[];
}

const ACTIONS: QuickAction[] = [
  // Navigation
  { id: "my-risk", label: "My Risk", description: "Compute personalized breast cancer risk", category: "navigate", href: "/my-risk", icon: <Shield className="h-4 w-4 text-emerald-600" />, shortcut: "R", keywords: ["risk", "5-year", "lifetime", "cancer", "assessment"] },
  { id: "my-route", label: "My Route", description: "Personalized screening route on benefit-harm frontier", category: "navigate", href: "/my-route", icon: <Activity className="h-4 w-4 text-primary" />, shortcut: "O", keywords: ["route", "screening", "personalized", "frontier"] },
  { id: "clinician", label: "Clinician Dashboard", description: "Full clinical view with DICOM, AI, CDS", category: "navigate", href: "/clinician", icon: <Stethoscope className="h-4 w-4 text-blue-600" />, shortcut: "C", keywords: ["clinician", "clinical", "dicom", "dashboard", "doctor"] },
  { id: "breast-model", label: "Breast Model Viewer", description: "3D breast tissue segmentation viewer", category: "navigate", href: "/breast-model", icon: <Layers className="h-4 w-4 text-pink-600" />, keywords: ["breast", "model", "3d", "segmentation", "tissue", "fgt"] },
  { id: "genetic-risk", label: "Genetic Risk", description: "BRCA1/2, PALB2, polygenic risk panels", category: "navigate", href: "/genetic-risk", icon: <Dna className="h-4 w-4 text-rose-600" />, shortcut: "G", keywords: ["genetic", "brca", "palb2", "chek2", "polygenic"] },
  { id: "patient-timeline", label: "Patient Timeline", description: "Longitudinal screening history", category: "navigate", href: "/patient-timeline", icon: <Clock className="h-4 w-4 text-amber-600" />, keywords: ["timeline", "history", "longitudinal", "screening"] },
  { id: "clinical-trials", label: "Clinical Trials", description: "Matched trial finder and chemoprevention", category: "navigate", href: "/clinical-trials", icon: <FlaskConical className="h-4 w-4 text-teal-600" />, keywords: ["trial", "clinical", "chemo", "prevention"] },
  { id: "explainability", label: "Explainability", description: "SHAP, attention maps, causal graphs", category: "navigate", href: "/explainability", icon: <Lightbulb className="h-4 w-4 text-amber-600" />, keywords: ["shap", "explain", "attention", "causal", "counterfactual"] },
  { id: "digital-twin", label: "Digital Twin", description: "Multi-policy patient simulation", category: "navigate", href: "/digital-twin", icon: <Brain className="h-4 w-4 text-purple-600" />, keywords: ["digital", "twin", "simulation", "policy"] },
  { id: "population", label: "Population Explorer", description: "County-level screening map", category: "navigate", href: "/population", icon: <Map className="h-4 w-4 text-green-600" />, keywords: ["population", "county", "map", "geographic"] },
  { id: "pareto", label: "Pareto Explorer", description: "Benefit-harm trade-off frontier", category: "navigate", href: "/pareto-explorer", icon: <LineChart className="h-4 w-4 text-pink-600" />, keywords: ["pareto", "frontier", "tradeoff", "benefit", "harm"] },
  { id: "cohort", label: "Cohort Builder", description: "Visual query builder for patient cohorts", category: "navigate", href: "/cohort-builder", icon: <Search className="h-4 w-4 text-sky-600" />, keywords: ["cohort", "query", "filter", "builder"] },
  { id: "analytics", label: "Analytics", description: "Aggregate screening metrics", category: "navigate", href: "/analytics", icon: <BarChart3 className="h-4 w-4 text-emerald-600" />, keywords: ["analytics", "metrics", "aggregate", "trends"] },
  { id: "equity-dashboard", label: "Equity Dashboard", description: "Disparity detection and fairness monitoring", category: "navigate", href: "/equity-dashboard", icon: <Scale className="h-4 w-4 text-yellow-600" />, keywords: ["equity", "disparity", "fairness", "demographic"] },
  { id: "compare", label: "Compare Routes", description: "USPSTF, ACS, ACR, NCCN comparison", category: "navigate", href: "/compare", icon: <BarChart3 className="h-4 w-4 text-orange-600" />, keywords: ["compare", "guideline", "uspstf", "acs", "acr", "nccn"] },
  { id: "workflow", label: "Workflow Dashboard", description: "Track screening workflow status", category: "navigate", href: "/workflow-dashboard", icon: <Workflow className="h-4 w-4 text-cyan-600" />, keywords: ["workflow", "task", "tracking"] },
  { id: "omop", label: "OMOP Explorer", description: "Browse OMOP CDM records", category: "navigate", href: "/omop-explorer", icon: <Database className="h-4 w-4 text-orange-600" />, keywords: ["omop", "cdm", "data", "records"] },
  { id: "surveys", label: "Patient Surveys", description: "PRO instruments and questionnaires", category: "navigate", href: "/surveys", icon: <ClipboardList className="h-4 w-4 text-emerald-600" />, keywords: ["survey", "pro", "questionnaire", "phq", "anxiety"] },
  { id: "vault", label: "Secure Vault", description: "Encrypted document storage", category: "navigate", href: "/vault", icon: <Lock className="h-4 w-4 text-indigo-600" />, keywords: ["vault", "document", "storage", "encrypted", "hipaa"] },
  { id: "audit", label: "Audit Log", description: "HIPAA audit trail", category: "navigate", href: "/audit-log", icon: <ScrollText className="h-4 w-4 text-slate-600" />, keywords: ["audit", "log", "hipaa", "compliance", "access"] },
  { id: "dose", label: "Dose Tracker", description: "Cumulative radiation dose monitoring", category: "navigate", href: "/dose-tracker", icon: <Radiation className="h-4 w-4 text-amber-600" />, keywords: ["dose", "radiation", "cumulative", "mammogram", "exposure"] },
  { id: "reports", label: "Reports", description: "Structured screening reports", category: "navigate", href: "/reports", icon: <FileText className="h-4 w-4 text-slate-600" />, keywords: ["reports", "summary", "audit"] },
  { id: "settings", label: "Settings", description: "User preferences and configuration", category: "navigate", href: "/settings", icon: <Settings className="h-4 w-4 text-gray-600" />, shortcut: "S", keywords: ["settings", "preferences", "config"] },
  { id: "notifications", label: "Notifications", description: "Screening reminders and alerts", category: "navigate", href: "/notifications", icon: <Bell className="h-4 w-4 text-yellow-600" />, keywords: ["notifications", "alerts", "reminders"] },
  // Quick actions
  { id: "new-patient", label: "New Patient Intake", description: "Start guided onboarding wizard", category: "action", href: "/onboarding", icon: <Sparkles className="h-4 w-4 text-violet-600" />, shortcut: "N", keywords: ["new", "patient", "intake", "onboarding"] },
  { id: "shared-decision", label: "Start Shared Decision", description: "Begin patient-provider decision session", category: "action", href: "/shared-decision", icon: <Handshake className="h-4 w-4 text-sky-600" />, keywords: ["shared", "decision", "provider"] },
  { id: "what-if", label: "What-If Scenario", description: "Run counterfactual analysis", category: "action", href: "/what-if", icon: <Target className="h-4 w-4 text-rose-600" />, keywords: ["what-if", "scenario", "counterfactual"] },
  { id: "policy-sim", label: "Run Policy Simulation", description: "Start animated policy comparison", category: "action", href: "/policy-dashboard", icon: <PlayCircle className="h-4 w-4 text-violet-600" />, keywords: ["policy", "simulation", "animated"] },
  { id: "annotation", label: "Annotate Mammogram", description: "Open collaborative annotation workspace", category: "action", href: "/collaborative-annotation", icon: <PenTool className="h-4 w-4 text-indigo-600" />, keywords: ["annotate", "mammogram", "label", "multi-reader"] },
  { id: "equity-analysis", label: "Run Equity Analysis", description: "Racial/ethnic disparity analysis", category: "action", href: "/equity", icon: <Users className="h-4 w-4 text-teal-600" />, keywords: ["equity", "racial", "disparity", "analysis"] },
];

export default function QuickActionsPage() {
  const [query, setQuery] = useState("");
  const [selectedIdx, setSelectedIdx] = useState(0);
  const [recentIds, setRecentIds] = useState<string[]>(["clinician", "my-risk", "breast-model", "genetic-risk", "surveys"]);
  const [favoriteIds, setFavoriteIds] = useState<string[]>(["clinician", "my-risk", "breast-model"]);
  const inputRef = useRef<HTMLInputElement>(null);
  const router = useRouter();

  const results = useMemo(() => {
    if (!query.trim()) {
      const favs = ACTIONS.filter(a => favoriteIds.includes(a.id)).map(a => ({ ...a, category: "favorite" as const }));
      const recents = ACTIONS.filter(a => recentIds.includes(a.id) && !favoriteIds.includes(a.id)).map(a => ({ ...a, category: "recent" as const }));
      return [...favs, ...recents, ...ACTIONS.filter(a => !recentIds.includes(a.id) && !favoriteIds.includes(a.id))];
    }
    const q = query.toLowerCase();
    return ACTIONS
      .map(a => {
        let score = 0;
        if (a.label.toLowerCase().includes(q)) score += 10;
        if (a.description.toLowerCase().includes(q)) score += 5;
        if (a.keywords.some(k => k.includes(q))) score += 8;
        if (a.label.toLowerCase().startsWith(q)) score += 15;
        return { ...a, score };
      })
      .filter(a => a.score > 0)
      .sort((a, b) => b.score - a.score);
  }, [query, recentIds, favoriteIds]);

  const handleSelect = useCallback((action: QuickAction) => {
    setRecentIds(prev => [action.id, ...prev.filter(id => id !== action.id)].slice(0, 8));
    if (action.href) router.push(action.href);
  }, [router]);

  useEffect(() => {
    inputRef.current?.focus();
  }, []);

  useEffect(() => {
    setSelectedIdx(0);
  }, [query]);

  useEffect(() => {
    const handler = (e: KeyboardEvent) => {
      if (e.key === "ArrowDown") { e.preventDefault(); setSelectedIdx(i => Math.min(i + 1, results.length - 1)); }
      else if (e.key === "ArrowUp") { e.preventDefault(); setSelectedIdx(i => Math.max(i - 1, 0)); }
      else if (e.key === "Enter" && results[selectedIdx]) { handleSelect(results[selectedIdx]); }
    };
    window.addEventListener("keydown", handler);
    return () => window.removeEventListener("keydown", handler);
  }, [results, selectedIdx, handleSelect]);

  const toggleFavorite = (id: string) => {
    setFavoriteIds(prev => prev.includes(id) ? prev.filter(x => x !== id) : [...prev, id]);
  };

  const categoryLabel = (cat: string) => {
    return cat === "favorite" ? <><Star className="h-3 w-3 inline fill-current" /> Favorites</> : cat === "recent" ? "Recent" : cat === "action" ? "Quick Actions" : "Navigate";
  };

  let lastCategory = "";

  return (
    <div className="container mx-auto px-4 py-8">
      <div className="max-w-2xl mx-auto">
        {/* Header */}
        <div className="mb-6 text-center">
          <h1 className="text-2xl font-bold flex items-center justify-center gap-2">
            <Command className="h-6 w-6 text-gray-600" />
            Quick Actions
          </h1>
          <p className="text-sm text-gray-500 mt-1">
            Navigate anywhere, run actions, search features — keyboard-first for power users
          </p>
          <div className="flex items-center justify-center gap-2 mt-2 text-[10px] text-gray-400">
            <span className="px-1.5 py-0.5 bg-gray-100 rounded font-mono">↑↓</span> navigate
            <span className="px-1.5 py-0.5 bg-gray-100 rounded font-mono">Enter</span> select
            <span className="px-1.5 py-0.5 bg-gray-100 rounded font-mono">⌘K</span> focus
          </div>
        </div>

        {/* Search bar */}
        <div className="relative mb-4">
          <Command className="absolute left-4 top-1/2 -translate-y-1/2 h-5 w-5 text-gray-400" />
          <input
            ref={inputRef}
            type="text"
            value={query}
            onChange={e => setQuery(e.target.value)}
            placeholder="Type a command or search..."
            className="w-full pl-12 pr-10 py-3.5 border border-gray-200 rounded-xl text-base shadow-sm focus:outline-none focus:border-blue-400 focus:ring-2 focus:ring-blue-100"
          />
          {query && (
            <button onClick={() => setQuery("")} className="absolute right-4 top-1/2 -translate-y-1/2 text-gray-400 hover:text-gray-600">
              <X className="h-4 w-4" />
            </button>
          )}
        </div>

        {/* Results count */}
        <div className="text-xs text-gray-400 mb-2 px-1">
          {results.length} {query ? "results" : "actions available"}
        </div>

        {/* Results list */}
        <div className="bg-white rounded-xl border border-gray-200 shadow-sm overflow-hidden max-h-[60vh] overflow-y-auto">
          {results.map((action, idx) => {
            const showCategory = action.category !== lastCategory;
            lastCategory = action.category;
            return (
              <div key={action.id}>
                {showCategory && (
                  <div className="px-4 py-1.5 bg-gray-50 text-[10px] font-semibold text-gray-500 uppercase tracking-wider border-b border-gray-100">
                    {categoryLabel(action.category)}
                  </div>
                )}
                <div
                  onClick={() => handleSelect(action)}
                  onMouseEnter={() => setSelectedIdx(idx)}
                  className={`flex items-center gap-3 px-4 py-2.5 cursor-pointer transition-colors ${selectedIdx === idx ? "bg-blue-50" : "hover:bg-gray-50"}`}
                >
                  <div className="flex-shrink-0">{action.icon}</div>
                  <div className="flex-1 min-w-0">
                    <div className="flex items-center gap-2">
                      <span className="text-sm font-medium">{action.label}</span>
                      {action.category === "action" && (
                        <Zap className="h-3 w-3 text-amber-500" />
                      )}
                    </div>
                    <p className="text-[11px] text-gray-500 truncate">{action.description}</p>
                  </div>
                  <div className="flex items-center gap-2 flex-shrink-0">
                    <button onClick={e => { e.stopPropagation(); toggleFavorite(action.id); }}
                      className="p-1 rounded hover:bg-gray-100">
                      <Star className={`h-3 w-3 ${favoriteIds.includes(action.id) ? "text-amber-500 fill-amber-500" : "text-gray-300"}`} />
                    </button>
                    {action.shortcut && (
                      <span className="text-[10px] px-1.5 py-0.5 bg-gray-100 rounded font-mono text-gray-500">{action.shortcut}</span>
                    )}
                    <ArrowRight className="h-3.5 w-3.5 text-gray-300" />
                  </div>
                </div>
              </div>
            );
          })}
          {results.length === 0 && (
            <div className="p-8 text-center text-gray-500 text-sm">
              No matching actions found for &ldquo;{query}&rdquo;
            </div>
          )}
        </div>

        {/* Stats */}
        <div className="mt-6 grid grid-cols-3 gap-3">
          <div className="p-3 bg-white rounded-lg border border-gray-200 text-center">
            <div className="text-xl font-bold text-gray-900">{ACTIONS.length}</div>
            <div className="text-xs text-gray-500">Total Actions</div>
          </div>
          <div className="p-3 bg-white rounded-lg border border-gray-200 text-center">
            <div className="text-xl font-bold text-amber-600">{favoriteIds.length}</div>
            <div className="text-xs text-gray-500">Favorites</div>
          </div>
          <div className="p-3 bg-white rounded-lg border border-gray-200 text-center">
            <div className="text-xl font-bold text-blue-600">{recentIds.length}</div>
            <div className="text-xs text-gray-500">Recent</div>
          </div>
        </div>
      </div>
    </div>
  );
}
