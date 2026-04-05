// made by murari ambati
"use client";

import React, { useState, ReactNode } from "react";
import { CalendarDays, BarChart3, AlertTriangle, ClipboardList, Lock, TrendingUp, Target, Bell } from "lucide-react";
import { AIInsightsPanel } from "@/components/ai-insights-panel";

interface Notification {
  id: string;
  type: string;
  title: string;
  message: string;
  priority: "low" | "medium" | "high" | "critical";
  read: boolean;
  timestamp: string;
}

const MOCK_NOTIFICATIONS: Notification[] = [
  { id: "1", type: "screening_due", title: "Screening Due", message: "Patient P-001 (Jane Doe) is due for mammography screening. Last exam: 14 months ago.", priority: "high", read: false, timestamp: "2024-01-15 08:30" },
  { id: "2", type: "result_available", title: "Result Available", message: "BI-RADS assessment completed for Patient P-003. Result: BI-RADS 2 (Benign).", priority: "medium", read: false, timestamp: "2024-01-15 07:45" },
  { id: "3", type: "risk_change", title: "Risk Level Changed", message: "Patient P-007 risk reclassified from average to high due to new family history data.", priority: "critical", read: false, timestamp: "2024-01-14 16:20" },
  { id: "4", type: "guideline_update", title: "Guideline Updated", message: "USPSTF has released updated breast cancer screening recommendations (v2024.1).", priority: "low", read: true, timestamp: "2024-01-14 10:00" },
  { id: "5", type: "consent_expiring", title: "Consent Expiring", message: "Research data consent for Patient P-012 expires in 7 days. Renewal needed.", priority: "medium", read: true, timestamp: "2024-01-13 15:30" },
  { id: "6", type: "model_drift", title: "Model Drift Detected", message: "Risk prediction model v2.3 showing calibration drift (ECE: 0.12 > threshold 0.08).", priority: "high", read: false, timestamp: "2024-01-13 12:00" },
  { id: "7", type: "simulation_complete", title: "Simulation Complete", message: "Monte Carlo simulation run #42 completed. 10,000 trajectories processed.", priority: "low", read: true, timestamp: "2024-01-12 22:45" },
];

export default function NotificationCenterPage() {
  const [notifications, setNotifications] = useState(MOCK_NOTIFICATIONS);
  const [filter, setFilter] = useState("all");

  const unreadCount = notifications.filter((n) => !n.read).length;

  const filtered = notifications.filter((n) => {
    if (filter === "unread") return !n.read;
    if (filter === "critical") return n.priority === "critical" || n.priority === "high";
    return true;
  });

  const markRead = (id: string) => {
    setNotifications((prev) => prev.map((n) => (n.id === id ? { ...n, read: true } : n)));
  };

  const markAllRead = () => {
    setNotifications((prev) => prev.map((n) => ({ ...n, read: true })));
  };

  const priorityColor = (p: string) => {
    switch (p) {
      case "critical": return "bg-red-100 text-red-700 border-red-200";
      case "high": return "bg-orange-100 text-orange-700 border-orange-200";
      case "medium": return "bg-yellow-100 text-yellow-700 border-yellow-200";
      default: return "bg-gray-100 text-gray-600 border-gray-200";
    }
  };

  const typeIcon = (t: string): ReactNode => {
    switch (t) {
      case "screening_due": return <CalendarDays className="h-4 w-4" />;
      case "result_available": return <BarChart3 className="h-4 w-4" />;
      case "risk_change": return <AlertTriangle className="h-4 w-4" />;
      case "guideline_update": return <ClipboardList className="h-4 w-4" />;
      case "consent_expiring": return <Lock className="h-4 w-4" />;
      case "model_drift": return <TrendingUp className="h-4 w-4" />;
      case "simulation_complete": return <Target className="h-4 w-4" />;
      default: return <Bell className="h-4 w-4" />;
    }
  };

  return (
    <div className="container mx-auto px-4 py-8">
      <div className="max-w-3xl mx-auto">
        <div className="flex justify-between items-center mb-6">
          <div>
            <h1 className="text-2xl font-bold">Notifications</h1>
            <p className="text-gray-500">{unreadCount} unread notification{unreadCount !== 1 ? "s" : ""}</p>
          </div>
          <button
            onClick={markAllRead}
            className="text-sm text-blue-600 hover:underline"
          >
            Mark all as read
          </button>
        </div>

        {/* Filters */}
        <div className="flex gap-2 mb-6">
          {[
            { key: "all", label: "All" },
            { key: "unread", label: `Unread (${unreadCount})` },
            { key: "critical", label: "Priority" },
          ].map((f) => (
            <button
              key={f.key}
              onClick={() => setFilter(f.key)}
              className={`px-4 py-2 rounded-lg text-sm ${
                filter === f.key ? "bg-blue-600 text-white" : "bg-white border"
              }`}
            >
              {f.label}
            </button>
          ))}
        </div>

        {/* Notification List */}
        <div className="space-y-2">
          {filtered.map((n) => (
            <div
              key={n.id}
              className={`p-4 rounded-xl border cursor-pointer transition-all ${
                n.read ? "bg-white" : "bg-blue-50 border-blue-200"
              }`}
              onClick={() => markRead(n.id)}
            >
              <div className="flex items-start gap-3">
                <span className="text-xl mt-0.5">{typeIcon(n.type)}</span>
                <div className="flex-1">
                  <div className="flex justify-between items-start">
                    <div className="flex items-center gap-2">
                      <span className={`font-medium ${!n.read ? "text-blue-900" : ""}`}>{n.title}</span>
                      <span className={`text-xs px-2 py-0.5 rounded border ${priorityColor(n.priority)}`}>
                        {n.priority}
                      </span>
                    </div>
                    <span className="text-xs text-gray-400">{n.timestamp}</span>
                  </div>
                  <p className="text-sm text-gray-600 mt-1">{n.message}</p>
                </div>
                {!n.read && <div className="w-2 h-2 rounded-full bg-blue-500 mt-2" />}
              </div>
            </div>
          ))}
        </div>

        <div className="mt-6">
          <AIInsightsPanel
            feature="Clinical Notifications"
            prompt="Provide best practices for clinical notification management in breast cancer screening programs. Cover: critical vs routine alert prioritization, MQSA-required tracking notifications (abnormal results follow-up within 5 business days), overdue screening reminders, result communication timelines, how to reduce alert fatigue, integration with EHR notification systems, and patient-facing notifications for screening reminders. Include regulatory requirements from MQSA and ACR."
            title="AI Notification Guidance"
          />
        </div>
      </div>
    </div>
  );
}
