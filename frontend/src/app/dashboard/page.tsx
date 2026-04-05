// made by murari ambati
"use client";

import { useAuthStore } from "@/stores/auth-store";
import { Activity, BarChart3, Shield, Users, Clock, Bell, Radiation, FileText, Brain, Stethoscope, TrendingUp, AlertTriangle, CheckCircle2, ArrowRight } from "lucide-react";
import Link from "next/link";

export default function DashboardPage() {
  const user = useAuthStore((s) => s.user);
  const sessionStart = useAuthStore((s) => s.sessionStart);

  if (!user) return null;

  const isClinicianOrAdmin = user.role === "clinician" || user.role === "admin";
  const greeting = new Date().getHours() < 12 ? "Good morning" : new Date().getHours() < 17 ? "Good afternoon" : "Good evening";

  return (
    <div className="container mx-auto px-4 py-8">
      {/* Welcome banner */}
      <div className="mb-8 p-6 bg-gradient-to-r from-primary/5 via-blue-50 to-white rounded-2xl border border-gray-200">
        <h1 className="text-2xl font-bold mb-1">
          {greeting}, {user.firstName}
        </h1>
        <p className="text-sm text-gray-500">
          {user.role === "clinician" && `${user.title} — ${user.department}`}
          {user.role === "patient" && "Your personalized breast cancer screening portal"}
          {user.role === "admin" && `${user.department} — System Administration`}
          {user.role === "researcher" && `${user.title} — ${user.department}`}
        </p>
      </div>

      {/* Status cards */}
      <div className="grid grid-cols-4 gap-4 mb-8">
        <StatusCard icon={<Shield className="h-5 w-5 text-emerald-600" />} label="Risk Level" value={user.role === "patient" ? "Intermediate" : "24 Patients"} sub={user.role === "patient" ? "5-yr: 3.2% — Lifetime: 18.7%" : "Active panel today"} color="emerald" />
        <StatusCard icon={<Clock className="h-5 w-5 text-blue-600" />} label="Next Screening" value={user.role === "patient" ? "Apr 15, 2026" : "3 Pending"} sub={user.role === "patient" ? "Bilateral mammogram scheduled" : "Results awaiting review"} color="blue" />
        <StatusCard icon={<Bell className="h-5 w-5 text-amber-600" />} label="Notifications" value="4 New" sub="2 results, 1 reminder, 1 update" color="amber" />
        <StatusCard icon={<Radiation className="h-5 w-5 text-violet-600" />} label="Dose Status" value="4.31 mSv" sub="Lifetime — well within limits" color="violet" />
      </div>

      <div className="grid grid-cols-12 gap-6">
        {/* Main content */}
        <div className="col-span-8">
          {/* Quick actions */}
          <div className="mb-6">
            <h2 className="text-sm font-semibold text-gray-600 uppercase tracking-wider mb-3">Quick Actions</h2>
            <div className="grid grid-cols-3 gap-3">
              <QuickAction href="/my-risk" icon={<Shield className="h-5 w-5 text-emerald-600" />} label="View Risk Profile" desc="5-year and lifetime assessment" />
              <QuickAction href="/my-route" icon={<Activity className="h-5 w-5 text-primary" />} label="Screening Route" desc="Personalized policy recommendation" />
              <QuickAction href="/surveys" icon={<FileText className="h-5 w-5 text-violet-600" />} label="Complete Survey" desc="PHQ-4 due in 3 days" />
              {isClinicianOrAdmin && (
                <>
                  <QuickAction href="/clinician" icon={<Stethoscope className="h-5 w-5 text-blue-600" />} label="Clinical Workup" desc="DICOM viewer and AI overlay" />
                  <QuickAction href="/workflow-dashboard" icon={<TrendingUp className="h-5 w-5 text-cyan-600" />} label="Workflow Queue" desc="7 tasks pending review" />
                  <QuickAction href="/audit-log" icon={<FileText className="h-5 w-5 text-orange-600" />} label="Audit Trail" desc="HIPAA compliance log" />
                </>
              )}
              {!isClinicianOrAdmin && (
                <>
                  <QuickAction href="/shared-decision" icon={<Users className="h-5 w-5 text-sky-600" />} label="Shared Decision" desc="Review with your provider" />
                  <QuickAction href="/dose-tracker" icon={<Radiation className="h-5 w-5 text-amber-600" />} label="Dose Tracker" desc="Cumulative radiation log" />
                  <QuickAction href="/vault" icon={<Shield className="h-5 w-5 text-emerald-600" />} label="Document Vault" desc="Access secure records" />
                </>
              )}
            </div>
          </div>

          {/* Recent activity */}
          <div>
            <h2 className="text-sm font-semibold text-gray-600 uppercase tracking-wider mb-3">Recent Activity</h2>
            <div className="bg-white rounded-xl border border-gray-200 divide-y divide-gray-100">
              <ActivityRow icon={<CheckCircle2 className="h-4 w-4 text-green-500" />} title="Bilateral Screening Mammogram" detail="BI-RADS 2 — Benign finding" time="Feb 15, 2026" />
              <ActivityRow icon={<FileText className="h-4 w-4 text-blue-500" />} title="PHQ-4 Survey Completed" detail="Score: 3/16 — Normal range" time="Feb 10, 2026" />
              <ActivityRow icon={<Brain className="h-4 w-4 text-purple-500" />} title="Risk Assessment Updated" detail="Tyrer-Cuzick model recalculated" time="Feb 8, 2026" />
              <ActivityRow icon={<Shield className="h-4 w-4 text-emerald-500" />} title="BRCA2 Genetic Panel" detail="Negative — No pathogenic variants detected" time="Jan 20, 2026" />
              <ActivityRow icon={<AlertTriangle className="h-4 w-4 text-amber-500" />} title="Screening Reminder Sent" detail="Annual mammogram — schedule confirmed" time="Jan 5, 2026" />
            </div>
          </div>
        </div>

        {/* Sidebar */}
        <div className="col-span-4 space-y-4">
          {/* Risk snapshot */}
          <div className="bg-white rounded-xl border border-gray-200 p-4">
            <h3 className="text-xs font-semibold text-gray-500 uppercase mb-3">Risk Snapshot</h3>
            <div className="space-y-3">
              <RiskBar label="5-Year Risk" value={3.2} max={10} color="emerald" />
              <RiskBar label="10-Year Risk" value={6.1} max={20} color="blue" />
              <RiskBar label="Lifetime Risk" value={18.7} max={50} color="violet" />
            </div>
            <Link href="/my-risk" className="flex items-center justify-center gap-1 mt-4 text-xs text-primary font-medium hover:underline">
              View Full Assessment <ArrowRight className="h-3 w-3" />
            </Link>
          </div>

          {/* Upcoming */}
          <div className="bg-white rounded-xl border border-gray-200 p-4">
            <h3 className="text-xs font-semibold text-gray-500 uppercase mb-3">Upcoming</h3>
            <div className="space-y-2">
              <UpcomingItem date="Apr 15" title="Bilateral Mammogram" location="Duke Breast Imaging" />
              <UpcomingItem date="Apr 20" title="PHQ-4 Survey Due" location="Complete online" />
              <UpcomingItem date="May 1" title="Follow-up with Dr. Chen" location="Telehealth" />
            </div>
          </div>

          {/* Care team */}
          <div className="bg-white rounded-xl border border-gray-200 p-4">
            <h3 className="text-xs font-semibold text-gray-500 uppercase mb-3">Care Team</h3>
            <div className="space-y-2">
              <TeamMember name="Dr. Maria Chen" role="Breast Imaging Radiologist" initials="MC" />
              <TeamMember name="Dr. Amanda Liu" role="Primary Care Physician" initials="AL" />
              <TeamMember name="Dr. Priya Sharma" role="Genetic Counselor" initials="PS" />
            </div>
          </div>
        </div>
      </div>
    </div>
  );
}

function StatusCard({ icon, label, value, sub, color }: { icon: React.ReactNode; label: string; value: string; sub: string; color: string }) {
  return (
    <div className="bg-white rounded-xl border border-gray-200 p-4">
      <div className="flex items-center gap-2 mb-2">
        {icon}
        <span className="text-xs text-gray-500 font-medium">{label}</span>
      </div>
      <div className="text-lg font-bold">{value}</div>
      <div className="text-[10px] text-gray-400 mt-0.5">{sub}</div>
    </div>
  );
}

function QuickAction({ href, icon, label, desc }: { href: string; icon: React.ReactNode; label: string; desc: string }) {
  return (
    <Link href={href} className="group p-4 bg-white rounded-xl border border-gray-200 hover:border-primary/30 hover:shadow-sm transition-all">
      <div className="mb-2">{icon}</div>
      <div className="text-sm font-semibold group-hover:text-primary">{label}</div>
      <div className="text-[10px] text-gray-400">{desc}</div>
    </Link>
  );
}

function ActivityRow({ icon, title, detail, time }: { icon: React.ReactNode; title: string; detail: string; time: string }) {
  return (
    <div className="flex items-center gap-3 px-4 py-3">
      {icon}
      <div className="flex-1 min-w-0">
        <div className="text-sm font-medium truncate">{title}</div>
        <div className="text-[10px] text-gray-400">{detail}</div>
      </div>
      <span className="text-[10px] text-gray-400 flex-shrink-0">{time}</span>
    </div>
  );
}

function RiskBar({ label, value, max, color }: { label: string; value: number; max: number; color: string }) {
  return (
    <div>
      <div className="flex justify-between text-xs mb-1">
        <span className="text-gray-600">{label}</span>
        <span className="font-mono font-medium">{value}%</span>
      </div>
      <div className="h-2 bg-gray-100 rounded-full overflow-hidden">
        <div className={`h-full rounded-full bg-${color}-400`} style={{ width: `${(value / max) * 100}%` }} />
      </div>
    </div>
  );
}

function UpcomingItem({ date, title, location }: { date: string; title: string; location: string }) {
  return (
    <div className="flex items-start gap-3">
      <div className="text-center flex-shrink-0 bg-primary/5 rounded-lg px-2 py-1">
        <div className="text-xs font-bold text-primary">{date}</div>
      </div>
      <div>
        <div className="text-xs font-medium">{title}</div>
        <div className="text-[10px] text-gray-400">{location}</div>
      </div>
    </div>
  );
}

function TeamMember({ name, role, initials }: { name: string; role: string; initials: string }) {
  return (
    <div className="flex items-center gap-2.5">
      <div className="h-7 w-7 rounded-full bg-primary/10 flex items-center justify-center text-[10px] font-bold text-primary flex-shrink-0">
        {initials}
      </div>
      <div>
        <div className="text-xs font-medium">{name}</div>
        <div className="text-[10px] text-gray-400">{role}</div>
      </div>
    </div>
  );
}
