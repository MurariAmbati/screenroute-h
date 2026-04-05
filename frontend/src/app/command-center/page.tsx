// made by murari ambati
"use client";

import { useEffect, useState, useMemo } from "react";
import { useScreeningProfileStore } from "@/stores/screening-profile-store";
import {
  Activity, Shield, Clock, Trophy, Star, Target,
  AlertTriangle, CheckCircle2, ChevronRight, Calendar,
  TrendingUp, Award, Zap, Heart, BarChart3, Users,
} from "lucide-react";

const LEVEL_NAMES = [
  "", "Screening Novice", "Informed Patient", "Risk Aware", "Data Driven",
  "Proactive Screener", "Health Champion", "Screening Expert", "Clinical Scholar",
  "Screening Master", "Elite Advocate",
];

const LEVEL_THRESHOLDS = [0, 100, 300, 600, 1000, 1500, 2200, 3000, 4000, 5500];

const BADGE_META: Record<string, { label: string; icon: React.ReactNode; desc: string }> = {
  profile_complete: { label: "Profile Complete", icon: <CheckCircle2 className="h-4 w-4" />, desc: "Completed all profile steps" },
  first_screening: { label: "First Screen", icon: <Shield className="h-4 w-4" />, desc: "Logged first screening event" },
  screening_veteran: { label: "Veteran", icon: <Award className="h-4 w-4" />, desc: "Logged 5+ screening events" },
  intervention_explorer: { label: "Intervention Explorer", icon: <Zap className="h-4 w-4" />, desc: "Activated an intervention" },
  risk_explorer: { label: "Risk Explorer", icon: <TrendingUp className="h-4 w-4" />, desc: "Explored risk trajectory" },
  adherence_star: { label: "Adherence Star", icon: <Star className="h-4 w-4" />, desc: "Maintained 80%+ adherence" },
};

const ALL_BADGE_IDS = Object.keys(BADGE_META);

interface MilestoneItem {
  id: string;
  label: string;
  desc: string;
  href: string;
  done: boolean;
  xpReward: number;
}

export default function CommandCenterPage() {
  const store = useScreeningProfileStore();
  const [mounted, setMounted] = useState(false);

  useEffect(() => {
    store.hydrate();
    setMounted(true);
  }, []); // eslint-disable-line react-hooks/exhaustive-deps

  const adherence = useMemo(() => (mounted ? store.getAdherenceScore() : 0), [mounted, store]);
  const completeness = useMemo(() => (mounted ? store.getProfileCompleteness() : 0), [mounted, store]);
  const riskScore = useMemo(() => (mounted ? store.getCompositeRiskScore() : 0), [mounted, store]);

  const xpForNext = LEVEL_THRESHOLDS[Math.min(store.level, LEVEL_THRESHOLDS.length - 1)] || 5500;
  const xpForCurrent = LEVEL_THRESHOLDS[Math.max(0, store.level - 1)] || 0;
  const xpProgress = xpForNext > xpForCurrent ? ((store.xp - xpForCurrent) / (xpForNext - xpForCurrent)) * 100 : 100;

  const milestones: MilestoneItem[] = [
    { id: "profile", label: "Complete Your Profile", desc: "Fill out all 6 sections of your health profile", href: "/profile-builder", done: store.profileComplete, xpReward: 300 },
    { id: "first_screen", label: "Log First Screening", desc: "Record your first mammogram or MRI", href: "/adherence", done: store.screeningEvents.length > 0, xpReward: 100 },
    { id: "risk_check", label: "Check Risk Trajectory", desc: "View your personalized risk curves", href: "/risk-trajectory", done: store.badges.includes("risk_explorer"), xpReward: 75 },
    { id: "intervention", label: "Explore Interventions", desc: "Toggle at least one risk-reduction intervention", href: "/risk-trajectory", done: store.badges.includes("intervention_explorer"), xpReward: 75 },
    { id: "five_screens", label: "Log 5 Screening Events", desc: "Build your complete screening history", href: "/adherence", done: store.screeningEvents.length >= 5, xpReward: 150 },
    { id: "adherence_80", label: "Reach 80% Adherence", desc: "Maintain screening per recommended guidelines", href: "/adherence", done: adherence >= 80, xpReward: 200 },
  ];

  const completedMilestones = milestones.filter((m) => m.done).length;

  // Next screening countdown
  const lastMammo = store.screeningEvents
    .filter((e) => e.type === "mammogram")
    .sort((a, b) => new Date(b.date).getTime() - new Date(a.date).getTime())[0];
  const nextScreeningDate = lastMammo
    ? new Date(new Date(lastMammo.date).getTime() + 365.25 * 24 * 3600 * 1000)
    : null;
  const daysUntilNext = nextScreeningDate
    ? Math.ceil((nextScreeningDate.getTime() - Date.now()) / (24 * 3600 * 1000))
    : null;

  const riskCategory = riskScore >= 50 ? "High" : riskScore >= 25 ? "Moderate" : "Average";
  const riskColor = riskScore >= 50 ? "text-red-600" : riskScore >= 25 ? "text-amber-600" : "text-emerald-600";
  const riskBg = riskScore >= 50 ? "bg-red-50 border-red-200" : riskScore >= 25 ? "bg-amber-50 border-amber-200" : "bg-emerald-50 border-emerald-200";

  if (!mounted) {
    return (
      <div className="min-h-screen flex items-center justify-center">
        <div className="h-5 w-5 border-2 border-primary/30 border-t-primary rounded-full animate-spin" />
      </div>
    );
  }

  return (
    <div className="container mx-auto px-4 py-8">
      <div className="max-w-7xl mx-auto">
        {/* Header with level */}
        <div className="flex items-start justify-between mb-8">
          <div>
            <h1 className="text-2xl font-bold flex items-center gap-2">
              <Activity className="h-6 w-6 text-primary" />
              Screening Command Center
            </h1>
            <p className="text-gray-500 text-sm mt-1">
              Your personalized screening mission control — track, monitor, and progress
            </p>
          </div>

          {/* Level badge */}
          <div className="flex items-center gap-3 bg-white rounded-xl border border-gray-200 px-4 py-3">
            <div className="relative">
              <div className="h-12 w-12 rounded-full bg-gradient-to-br from-primary to-violet-600 flex items-center justify-center text-white font-bold text-lg">
                {store.level}
              </div>
              <div className="absolute -top-1 -right-1 h-5 w-5 rounded-full bg-amber-400 flex items-center justify-center">
                <Star className="h-3 w-3 text-amber-900" />
              </div>
            </div>
            <div>
              <div className="text-sm font-bold">{LEVEL_NAMES[store.level] || "Elite"}</div>
              <div className="text-xs text-gray-500">{store.xp} XP</div>
              <div className="w-24 h-1.5 bg-gray-100 rounded-full mt-1">
                <div
                  className="h-full bg-gradient-to-r from-primary to-violet-500 rounded-full transition-all duration-700"
                  style={{ width: `${Math.min(100, xpProgress)}%` }}
                />
              </div>
            </div>
          </div>
        </div>

        {/* Top row: 4 stat cards */}
        <div className="grid grid-cols-4 gap-4 mb-6">
          {/* Risk Score */}
          <div className={`rounded-xl border p-4 ${riskBg}`}>
            <div className="flex items-center justify-between mb-2">
              <span className="text-xs font-medium text-gray-600">Risk Score</span>
              <Shield className={`h-4 w-4 ${riskColor}`} />
            </div>
            <div className={`text-3xl font-bold ${riskColor}`}>{riskScore}</div>
            <div className="text-xs text-gray-500 mt-1">{riskCategory} Risk</div>
          </div>

          {/* Adherence */}
          <div className="rounded-xl border border-gray-200 bg-white p-4">
            <div className="flex items-center justify-between mb-2">
              <span className="text-xs font-medium text-gray-600">Adherence</span>
              <Target className="h-4 w-4 text-blue-600" />
            </div>
            <div className="text-3xl font-bold text-blue-600">{adherence}%</div>
            <div className="w-full h-1.5 bg-gray-100 rounded-full mt-2">
              <div className="h-full bg-blue-500 rounded-full transition-all" style={{ width: `${adherence}%` }} />
            </div>
          </div>

          {/* Profile */}
          <div className="rounded-xl border border-gray-200 bg-white p-4">
            <div className="flex items-center justify-between mb-2">
              <span className="text-xs font-medium text-gray-600">Profile</span>
              <Users className="h-4 w-4 text-violet-600" />
            </div>
            <div className="text-3xl font-bold text-violet-600">{completeness}%</div>
            <div className="w-full h-1.5 bg-gray-100 rounded-full mt-2">
              <div className="h-full bg-violet-500 rounded-full transition-all" style={{ width: `${completeness}%` }} />
            </div>
          </div>

          {/* Next Screening */}
          <div className="rounded-xl border border-gray-200 bg-white p-4">
            <div className="flex items-center justify-between mb-2">
              <span className="text-xs font-medium text-gray-600">Next Screen</span>
              <Calendar className="h-4 w-4 text-gray-500" />
            </div>
            {daysUntilNext !== null ? (
              <>
                <div className={`text-3xl font-bold ${daysUntilNext < 0 ? "text-red-600" : daysUntilNext < 30 ? "text-amber-600" : "text-gray-900"}`}>
                  {daysUntilNext < 0 ? "Overdue" : `${daysUntilNext}d`}
                </div>
                <div className="text-xs text-gray-500 mt-1">
                  {daysUntilNext < 0 ? `${Math.abs(daysUntilNext)} days past due` : "until recommended"}
                </div>
              </>
            ) : (
              <>
                <div className="text-3xl font-bold text-gray-400">—</div>
                <div className="text-xs text-gray-500 mt-1">No screenings logged</div>
              </>
            )}
          </div>
        </div>

        <div className="grid grid-cols-3 gap-6">
          {/* Left col: Milestones */}
          <div className="col-span-2 space-y-6">
            {/* Milestone tracker */}
            <div className="bg-white rounded-xl border border-gray-200 p-6">
              <div className="flex items-center justify-between mb-4">
                <h2 className="text-lg font-bold flex items-center gap-2">
                  <Trophy className="h-5 w-5 text-amber-500" />
                  Milestone Tracker
                </h2>
                <span className="text-sm text-gray-500">{completedMilestones}/{milestones.length} complete</span>
              </div>

              <div className="w-full h-2 bg-gray-100 rounded-full mb-6">
                <div
                  className="h-full bg-gradient-to-r from-amber-400 to-amber-500 rounded-full transition-all duration-700"
                  style={{ width: `${(completedMilestones / milestones.length) * 100}%` }}
                />
              </div>

              <div className="space-y-3">
                {milestones.map((m) => (
                  <a
                    key={m.id}
                    href={m.href}
                    className={`flex items-center gap-3 p-3 rounded-lg border transition-colors ${
                      m.done
                        ? "bg-emerald-50 border-emerald-200"
                        : "bg-white border-gray-200 hover:border-primary/30 hover:bg-primary/5"
                    }`}
                  >
                    <div className={`h-8 w-8 rounded-full flex items-center justify-center flex-shrink-0 ${
                      m.done ? "bg-emerald-500 text-white" : "bg-gray-100 text-gray-400"
                    }`}>
                      {m.done ? <CheckCircle2 className="h-4 w-4" /> : <Clock className="h-4 w-4" />}
                    </div>
                    <div className="flex-1 min-w-0">
                      <div className={`text-sm font-medium ${m.done ? "text-emerald-700 line-through" : ""}`}>{m.label}</div>
                      <div className="text-xs text-gray-500">{m.desc}</div>
                    </div>
                    <div className="flex items-center gap-2 flex-shrink-0">
                      <span className="text-xs font-medium text-amber-600 bg-amber-50 px-2 py-0.5 rounded-full">+{m.xpReward} XP</span>
                      {!m.done && <ChevronRight className="h-4 w-4 text-gray-400" />}
                    </div>
                  </a>
                ))}
              </div>
            </div>

            {/* Screening history */}
            <div className="bg-white rounded-xl border border-gray-200 p-6">
              <h2 className="text-lg font-bold mb-4 flex items-center gap-2">
                <BarChart3 className="h-5 w-5 text-blue-600" />
                Screening History
              </h2>
              {store.screeningEvents.length === 0 ? (
                <div className="text-center py-8">
                  <Calendar className="h-10 w-10 text-gray-300 mx-auto mb-3" />
                  <p className="text-sm text-gray-500 mb-2">No screening events logged yet</p>
                  <a href="/adherence" className="text-sm text-primary font-medium hover:underline">
                    Log your first screening →
                  </a>
                </div>
              ) : (
                <div className="space-y-2">
                  {store.screeningEvents
                    .sort((a, b) => new Date(b.date).getTime() - new Date(a.date).getTime())
                    .slice(0, 8)
                    .map((event) => (
                      <div key={event.id} className="flex items-center gap-3 p-2 rounded-lg hover:bg-gray-50">
                        <div className={`h-2 w-2 rounded-full flex-shrink-0 ${
                          event.result === "normal" ? "bg-emerald-500" :
                          event.result === "abnormal" ? "bg-red-500" :
                          event.result === "benign" ? "bg-amber-500" : "bg-gray-400"
                        }`} />
                        <div className="flex-1 min-w-0">
                          <span className="text-sm font-medium capitalize">{event.type.replace("_", " ")}</span>
                          <span className="text-xs text-gray-500 ml-2">{event.result}</span>
                        </div>
                        <span className="text-xs text-gray-400">{new Date(event.date).toLocaleDateString()}</span>
                      </div>
                    ))}
                  {store.screeningEvents.length > 8 && (
                    <a href="/adherence" className="block text-center text-xs text-primary font-medium mt-2 hover:underline">
                      View all {store.screeningEvents.length} events →
                    </a>
                  )}
                </div>
              )}
            </div>
          </div>

          {/* Right col: Badges + Quick actions */}
          <div className="space-y-6">
            {/* Badges */}
            <div className="bg-white rounded-xl border border-gray-200 p-6">
              <h2 className="text-lg font-bold mb-4 flex items-center gap-2">
                <Award className="h-5 w-5 text-violet-600" />
                Badges
              </h2>
              <div className="grid grid-cols-3 gap-3">
                {ALL_BADGE_IDS.map((id) => {
                  const meta = BADGE_META[id];
                  const earned = store.badges.includes(id);
                  return (
                    <div
                      key={id}
                      className={`flex flex-col items-center text-center p-3 rounded-xl transition-colors ${
                        earned ? "bg-violet-50 border border-violet-200" : "bg-gray-50 border border-gray-100 opacity-40"
                      }`}
                      title={meta.desc}
                    >
                      <div className={`h-8 w-8 rounded-full flex items-center justify-center mb-1 ${
                        earned ? "bg-violet-100 text-violet-600" : "bg-gray-200 text-gray-400"
                      }`}>
                        {meta.icon}
                      </div>
                      <span className="text-[10px] font-medium leading-tight">{meta.label}</span>
                    </div>
                  );
                })}
              </div>
            </div>

            {/* Active interventions */}
            <div className="bg-white rounded-xl border border-gray-200 p-6">
              <h2 className="text-lg font-bold mb-4 flex items-center gap-2">
                <Heart className="h-5 w-5 text-rose-500" />
                Active Interventions
              </h2>
              {store.interventions.filter((i) => i.active).length === 0 ? (
                <div className="text-center py-4">
                  <p className="text-xs text-gray-500 mb-2">No active interventions</p>
                  <a href="/risk-trajectory" className="text-xs text-primary font-medium hover:underline">
                    Explore risk reduction options →
                  </a>
                </div>
              ) : (
                <div className="space-y-2">
                  {store.interventions.filter((i) => i.active).map((i) => (
                    <div key={i.id} className="flex items-center gap-2 p-2 rounded-lg bg-emerald-50 border border-emerald-200">
                      <CheckCircle2 className="h-3.5 w-3.5 text-emerald-600 flex-shrink-0" />
                      <span className="text-xs font-medium text-emerald-700">{i.name}</span>
                    </div>
                  ))}
                </div>
              )}
            </div>

            {/* Action alerts */}
            <div className="bg-white rounded-xl border border-gray-200 p-6">
              <h2 className="text-lg font-bold mb-4 flex items-center gap-2">
                <AlertTriangle className="h-5 w-5 text-amber-500" />
                Action Items
              </h2>
              <div className="space-y-2">
                {completeness < 100 && (
                  <a href="/profile-builder" className="flex items-center gap-2 p-2 rounded-lg bg-amber-50 border border-amber-200 hover:bg-amber-100 transition-colors">
                    <AlertTriangle className="h-3.5 w-3.5 text-amber-600 flex-shrink-0" />
                    <span className="text-xs font-medium text-amber-700">Complete your health profile ({completeness}%)</span>
                  </a>
                )}
                {store.screeningEvents.length === 0 && (
                  <a href="/adherence" className="flex items-center gap-2 p-2 rounded-lg bg-blue-50 border border-blue-200 hover:bg-blue-100 transition-colors">
                    <Calendar className="h-3.5 w-3.5 text-blue-600 flex-shrink-0" />
                    <span className="text-xs font-medium text-blue-700">Log your screening history</span>
                  </a>
                )}
                {daysUntilNext !== null && daysUntilNext < 0 && (
                  <div className="flex items-center gap-2 p-2 rounded-lg bg-red-50 border border-red-200">
                    <AlertTriangle className="h-3.5 w-3.5 text-red-600 flex-shrink-0" />
                    <span className="text-xs font-medium text-red-700">Screening overdue by {Math.abs(daysUntilNext)} days</span>
                  </div>
                )}
                {!store.badges.includes("intervention_explorer") && (
                  <a href="/risk-trajectory" className="flex items-center gap-2 p-2 rounded-lg bg-violet-50 border border-violet-200 hover:bg-violet-100 transition-colors">
                    <TrendingUp className="h-3.5 w-3.5 text-violet-600 flex-shrink-0" />
                    <span className="text-xs font-medium text-violet-700">Explore risk reduction interventions</span>
                  </a>
                )}
                {completeness >= 100 && store.screeningEvents.length > 0 && adherence >= 80 && (
                  <div className="flex items-center gap-2 p-2 rounded-lg bg-emerald-50 border border-emerald-200">
                    <CheckCircle2 className="h-3.5 w-3.5 text-emerald-600 flex-shrink-0" />
                    <span className="text-xs font-medium text-emerald-700">You're on track! Keep it up.</span>
                  </div>
                )}
              </div>
            </div>
          </div>
        </div>
      </div>
    </div>
  );
}
