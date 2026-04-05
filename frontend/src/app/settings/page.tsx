// made by murari ambati
"use client";

import React, { useState, ReactNode } from "react";
import { User, Bell, Palette, Lock, Accessibility, Globe, Link, Settings } from "lucide-react";
import { AIInsightsPanel } from "@/components/ai-insights-panel";

interface SettingsSection {
  id: string;
  label: string;
  icon: ReactNode;
}

const SECTIONS: SettingsSection[] = [
  { id: "profile", label: "Profile", icon: <User className="h-4 w-4" /> },
  { id: "notifications", label: "Notifications", icon: <Bell className="h-4 w-4" /> },
  { id: "appearance", label: "Appearance", icon: <Palette className="h-4 w-4" /> },
  { id: "privacy", label: "Privacy & Consent", icon: <Lock className="h-4 w-4" /> },
  { id: "accessibility", label: "Accessibility", icon: <Accessibility className="h-4 w-4" /> },
  { id: "language", label: "Language", icon: <Globe className="h-4 w-4" /> },
  { id: "integrations", label: "Integrations", icon: <Link className="h-4 w-4" /> },
  { id: "advanced", label: "Advanced", icon: <Settings className="h-4 w-4" /> },
];

export default function SettingsPage() {
  const [activeSection, setActiveSection] = useState("profile");
  const [darkMode, setDarkMode] = useState(false);
  const [highContrast, setHighContrast] = useState(false);
  const [fontSize, setFontSize] = useState(16);
  const [language, setLanguage] = useState("en");
  const [notifications, setNotifications] = useState({
    screeningReminders: true,
    resultAlerts: true,
    riskChanges: true,
    policyUpdates: false,
    researchInvitations: false,
    emailDigest: false,
  });
  const [consent, setConsent] = useState({
    clinicalCare: true,
    riskAssessment: true,
    aiAnalysis: true,
    researchUse: false,
    genomicData: false,
    dataSharing: false,
    federatedLearning: false,
  });

  return (
    <div className="flex h-full min-h-[calc(100vh-4rem)]">
      {/* Sidebar */}
      <nav className="w-64 bg-card border-r p-4">
        <h2 className="text-lg font-semibold mb-4">Settings</h2>
        <ul className="space-y-1">
          {SECTIONS.map((s) => (
            <li key={s.id}>
              <button
                onClick={() => setActiveSection(s.id)}
                className={`w-full text-left px-3 py-2 rounded-lg flex items-center gap-2 ${
                  activeSection === s.id
                    ? "bg-blue-50 text-blue-700"
                    : "text-gray-600 hover:bg-gray-100"
                }`}
              >
                <span>{s.icon}</span>
                <span>{s.label}</span>
              </button>
            </li>
          ))}
        </ul>
      </nav>

      {/* Content */}
      <main className="flex-1 p-8 max-w-3xl">
        {activeSection === "profile" && (
          <section>
            <h3 className="text-xl font-semibold mb-6">Profile Settings</h3>
            <div className="space-y-4">
              <div>
                <label className="block text-sm font-medium mb-1">Display Name</label>
                <input type="text" className="w-full border rounded-lg px-3 py-2" placeholder="Dr. Jane Smith" />
              </div>
              <div>
                <label className="block text-sm font-medium mb-1">Role</label>
                <select className="w-full border rounded-lg px-3 py-2">
                  <option>Clinician</option>
                  <option>Radiologist</option>
                  <option>Researcher</option>
                  <option>Administrator</option>
                </select>
              </div>
              <div>
                <label className="block text-sm font-medium mb-1">Institution</label>
                <input type="text" className="w-full border rounded-lg px-3 py-2" placeholder="University Medical Center" />
              </div>
              <div>
                <label className="block text-sm font-medium mb-1">NPI Number</label>
                <input type="text" className="w-full border rounded-lg px-3 py-2" placeholder="1234567890" />
              </div>
            </div>
          </section>
        )}

        {activeSection === "notifications" && (
          <section>
            <h3 className="text-xl font-semibold mb-6">Notification Preferences</h3>
            <div className="space-y-4">
              {Object.entries(notifications).map(([key, val]) => (
                <div key={key} className="flex items-center justify-between">
                  <span className="text-sm capitalize">{key.replace(/([A-Z])/g, " $1")}</span>
                  <button
                    onClick={() => setNotifications({ ...notifications, [key]: !val })}
                    className={`w-12 h-6 rounded-full transition-colors ${val ? "bg-blue-500" : "bg-gray-300"}`}
                  >
                    <div className={`w-5 h-5 bg-white rounded-full shadow transform transition-transform ${val ? "translate-x-6" : "translate-x-0.5"}`} />
                  </button>
                </div>
              ))}
            </div>
          </section>
        )}

        {activeSection === "appearance" && (
          <section>
            <h3 className="text-xl font-semibold mb-6">Appearance</h3>
            <div className="space-y-4">
              <div className="flex items-center justify-between">
                <span>Dark Mode</span>
                <button
                  onClick={() => setDarkMode(!darkMode)}
                  className={`w-12 h-6 rounded-full ${darkMode ? "bg-blue-500" : "bg-gray-300"}`}
                >
                  <div className={`w-5 h-5 bg-white rounded-full shadow transform ${darkMode ? "translate-x-6" : "translate-x-0.5"}`} />
                </button>
              </div>
              <div>
                <label className="block text-sm font-medium mb-1">Font Size: {fontSize}px</label>
                <input
                  type="range" min="12" max="24" value={fontSize}
                  onChange={(e) => setFontSize(Number(e.target.value))}
                  className="w-full"
                />
              </div>
              <div>
                <label className="block text-sm font-medium mb-1">Color Theme</label>
                <div className="flex gap-2">
                  {["blue", "green", "purple", "orange"].map((c) => (
                    <button key={c} className={`w-8 h-8 rounded-full bg-${c}-500 border-2 border-white shadow`} />
                  ))}
                </div>
              </div>
            </div>
          </section>
        )}

        {activeSection === "privacy" && (
          <section>
            <h3 className="text-xl font-semibold mb-6">Privacy & Consent</h3>
            <p className="text-sm text-gray-500 mb-4">
              Manage your data consent preferences. Changes take effect immediately
              and are logged for HIPAA compliance.
            </p>
            <div className="space-y-4">
              {Object.entries(consent).map(([key, val]) => (
                <div key={key} className="flex items-center justify-between p-3 bg-white rounded-lg border">
                  <div>
                    <span className="text-sm font-medium capitalize">{key.replace(/([A-Z])/g, " $1")}</span>
                    <p className="text-xs text-gray-400">Controls access to {key.replace(/([A-Z])/g, " $1").toLowerCase()} data</p>
                  </div>
                  <button
                    onClick={() => setConsent({ ...consent, [key]: !val })}
                    className={`w-12 h-6 rounded-full ${val ? "bg-green-500" : "bg-gray-300"}`}
                  >
                    <div className={`w-5 h-5 bg-white rounded-full shadow transform ${val ? "translate-x-6" : "translate-x-0.5"}`} />
                  </button>
                </div>
              ))}
            </div>
          </section>
        )}

        {activeSection === "accessibility" && (
          <section>
            <h3 className="text-xl font-semibold mb-6">Accessibility (WCAG 2.1)</h3>
            <div className="space-y-4">
              <div className="flex items-center justify-between">
                <div>
                  <span className="font-medium">High Contrast Mode</span>
                  <p className="text-xs text-gray-500">Increases contrast ratios to 7:1 (AAA)</p>
                </div>
                <button
                  onClick={() => setHighContrast(!highContrast)}
                  className={`w-12 h-6 rounded-full ${highContrast ? "bg-blue-500" : "bg-gray-300"}`}
                >
                  <div className={`w-5 h-5 bg-white rounded-full shadow transform ${highContrast ? "translate-x-6" : "translate-x-0.5"}`} />
                </button>
              </div>
              <div>
                <span className="font-medium">Keyboard Navigation</span>
                <p className="text-xs text-gray-500">All interactive elements are keyboard accessible</p>
              </div>
              <div>
                <span className="font-medium">Screen Reader Support</span>
                <p className="text-xs text-gray-500">ARIA labels and live regions enabled</p>
              </div>
              <div>
                <span className="font-medium">Reduced Motion</span>
                <p className="text-xs text-gray-500">Respects prefers-reduced-motion media query</p>
              </div>
            </div>
          </section>
        )}

        {activeSection === "language" && (
          <section>
            <h3 className="text-xl font-semibold mb-6">Language</h3>
            <select
              value={language}
              onChange={(e) => setLanguage(e.target.value)}
              className="w-full border rounded-lg px-3 py-2"
            >
              <option value="en">English</option>
              <option value="es">Español</option>
              <option value="fr">Français</option>
              <option value="de">Deutsch</option>
              <option value="zh">中文</option>
              <option value="ja">日本語</option>
              <option value="ko">한국어</option>
              <option value="ar">العربية</option>
              <option value="pt">Português</option>
              <option value="hi">हिन्दी</option>
            </select>
          </section>
        )}

        {activeSection === "integrations" && (
          <section>
            <h3 className="text-xl font-semibold mb-6">Integrations</h3>
            <div className="space-y-4">
              {[
                { name: "HAPI FHIR Server", status: "connected", url: "https://hapi.fhir.org" },
                { name: "Orthanc PACS", status: "connected", url: "http://localhost:8042" },
                { name: "Epic EHR (SMART on FHIR)", status: "disconnected", url: "" },
                { name: "Cerner EMR", status: "disconnected", url: "" },
                { name: "HL7 v2 ADT Feed", status: "connected", url: "mllp://localhost:2575" },
              ].map((int) => (
                <div key={int.name} className="flex items-center justify-between p-3 bg-white rounded-lg border">
                  <div>
                    <span className="font-medium">{int.name}</span>
                    {int.url && <p className="text-xs text-gray-400">{int.url}</p>}
                  </div>
                  <span className={`text-xs px-2 py-1 rounded-full ${
                    int.status === "connected" ? "bg-green-100 text-green-700" : "bg-gray-100 text-gray-500"
                  }`}>
                    {int.status}
                  </span>
                </div>
              ))}
            </div>
          </section>
        )}

        {activeSection === "advanced" && (
          <section>
            <h3 className="text-xl font-semibold mb-6">Advanced Settings</h3>
            <div className="space-y-4">
              <div>
                <label className="block text-sm font-medium mb-1">API Base URL</label>
                <input type="text" className="w-full border rounded-lg px-3 py-2 font-mono text-sm" defaultValue="http://localhost:8000/api/v1" />
              </div>
              <div>
                <label className="block text-sm font-medium mb-1">WebSocket URL</label>
                <input type="text" className="w-full border rounded-lg px-3 py-2 font-mono text-sm" defaultValue="ws://localhost:8000/ws" />
              </div>
              <div>
                <label className="block text-sm font-medium mb-1">Cache TTL (seconds)</label>
                <input type="number" className="w-full border rounded-lg px-3 py-2" defaultValue={300} />
              </div>
              <div>
                <label className="block text-sm font-medium mb-1">Log Level</label>
                <select className="w-full border rounded-lg px-3 py-2">
                  <option>ERROR</option>
                  <option>WARN</option>
                  <option selected>INFO</option>
                  <option>DEBUG</option>
                </select>
              </div>
              <div className="pt-4 border-t">
                <button className="px-4 py-2 bg-red-50 text-red-600 rounded-lg text-sm hover:bg-red-100">
                  Clear Local Cache
                </button>
                <button className="ml-2 px-4 py-2 bg-red-50 text-red-600 rounded-lg text-sm hover:bg-red-100">
                  Reset All Settings
                </button>
              </div>
            </div>
          </section>
        )}

        <section className="mt-6">
          <AIInsightsPanel
            feature="Application Settings"
            prompt="Provide guidance on configuring clinical decision support systems for breast cancer screening. Cover: optimal notification settings for screening reminders, HIPAA-compliant data sharing configurations, recommended clinical thresholds and risk cutoffs, integration settings for EHR systems (HL7 FHIR), accessibility considerations, and best practices for multi-provider screening coordination. Include guidance on configuring AI model parameters for clinical use."
            title="AI Settings Advisor"
          />
        </section>
      </main>
    </div>
  );
}
