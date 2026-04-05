// made by murari ambati
"use client";

import { useState, useMemo } from "react";
import { AIInsightsPanel } from "@/components/ai-insights-panel";
import {
  ScrollText, Filter, Search, Shield, AlertTriangle, Info, CheckCircle,
  User, Clock, Download, ChevronDown, Eye,
} from "lucide-react";

type Severity = "info" | "warning" | "critical" | "success";
type Category = "authentication" | "data_access" | "consent" | "export" | "system" | "clinical" | "sharing";

interface AuditEntry {
  id: string;
  timestamp: string;
  actor: string;
  actorRole: string;
  action: string;
  category: Category;
  severity: Severity;
  resource: string;
  ipAddress: string;
  details: string;
  outcome: "success" | "failure" | "denied";
}

const AUDIT_LOG: AuditEntry[] = [
  { id: "a1", timestamp: "2026-03-22 14:32:01", actor: "Dr. Sarah Chen", actorRole: "Oncologist", action: "Viewed patient risk assessment", category: "data_access", severity: "info", resource: "RiskAssessment/P-00847", ipAddress: "10.0.1.44", details: "Accessed 5-year and lifetime risk calculations for clinical review", outcome: "success" },
  { id: "a2", timestamp: "2026-03-22 14:28:15", actor: "System", actorRole: "Automated", action: "Consent verification check", category: "consent", severity: "info", resource: "Consent/P-00847/research", ipAddress: "10.0.0.1", details: "Verified active research consent before AI analysis — consent valid through 2027-01-10", outcome: "success" },
  { id: "a3", timestamp: "2026-03-22 13:45:00", actor: "Dr. Rodriguez", actorRole: "Radiologist", action: "Downloaded DICOM imaging series", category: "export", severity: "warning", resource: "DICOM/Series-4821", ipAddress: "10.0.2.18", details: "Full breast MRI series exported to workstation for 3D reconstruction — 156 MB", outcome: "success" },
  { id: "a4", timestamp: "2026-03-22 12:10:33", actor: "Unknown", actorRole: "N/A", action: "Failed login attempt", category: "authentication", severity: "critical", resource: "Auth/Portal", ipAddress: "203.0.113.42", details: "3 consecutive failed login attempts from external IP — account temporarily locked", outcome: "failure" },
  { id: "a5", timestamp: "2026-03-22 11:55:12", actor: "Patient", actorRole: "Patient", action: "Completed PHQ-4 survey", category: "clinical", severity: "info", resource: "Survey/PHQ4/S-1204", ipAddress: "192.168.1.15", details: "Patient completed depression/anxiety screener — score 5 (mild), no clinical flags triggered", outcome: "success" },
  { id: "a6", timestamp: "2026-03-22 11:30:00", actor: "Dr. Chen", actorRole: "Oncologist", action: "Shared report with external provider", category: "sharing", severity: "warning", resource: "Report/P-00847/Annual", ipAddress: "10.0.1.44", details: "Annual screening report shared with genetic counselor via secure FHIR endpoint", outcome: "success" },
  { id: "a7", timestamp: "2026-03-22 10:15:44", actor: "AI System", actorRole: "Automated", action: "Generated clinical insights", category: "data_access", severity: "info", resource: "AI/Insights/P-00847", ipAddress: "10.0.0.1", details: "AI model processed patient data for clinical decision support — 2847 tokens consumed", outcome: "success" },
  { id: "a8", timestamp: "2026-03-22 09:45:00", actor: "Nurse Williams", actorRole: "Nurse", action: "Updated patient demographics", category: "data_access", severity: "info", resource: "Patient/P-00847/Demographics", ipAddress: "10.0.3.22", details: "Updated insurance information and emergency contact", outcome: "success" },
  { id: "a9", timestamp: "2026-03-22 09:00:01", actor: "System", actorRole: "Automated", action: "Daily backup completed", category: "system", severity: "success", resource: "Backup/Daily/2026-03-22", ipAddress: "10.0.0.1", details: "Full encrypted backup to secondary data center — 4.2 GB, integrity hash verified", outcome: "success" },
  { id: "a10", timestamp: "2026-03-21 16:20:00", actor: "Dr. Patel", actorRole: "Surgeon", action: "Accessed genetic test results", category: "data_access", severity: "info", resource: "Genetics/BRCA/P-00847", ipAddress: "10.0.4.11", details: "Viewed BRCA2 pathogenic variant report for surgical planning consultation", outcome: "success" },
  { id: "a11", timestamp: "2026-03-21 15:00:00", actor: "Admin", actorRole: "IT Admin", action: "Revoked access for terminated employee", category: "authentication", severity: "warning", resource: "User/U-2234", ipAddress: "10.0.0.5", details: "Disabled account for Dr. Lee (transferred) — all active sessions terminated", outcome: "success" },
  { id: "a12", timestamp: "2026-03-21 14:30:22", actor: "Patient", actorRole: "Patient", action: "Revoked research consent", category: "consent", severity: "warning", resource: "Consent/P-00847/genomic_sharing", ipAddress: "192.168.1.15", details: "Patient withdrew genomic data sharing consent — federated learning participation suspended", outcome: "success" },
  { id: "a13", timestamp: "2026-03-21 10:00:00", actor: "System", actorRole: "Automated", action: "Vulnerability scan completed", category: "system", severity: "success", resource: "Security/Scan/Weekly", ipAddress: "10.0.0.1", details: "Weekly OWASP vulnerability scan — 0 critical, 0 high, 2 medium (patched), 5 low findings", outcome: "success" },
  { id: "a14", timestamp: "2026-03-20 16:45:00", actor: "Research Coord.", actorRole: "Research", action: "Attempted bulk export of patient cohort", category: "export", severity: "critical", resource: "Export/Cohort/C-445", ipAddress: "10.0.5.30", details: "Bulk export of 250 patient records denied — IRB approval not on file for requested data elements", outcome: "denied" },
  { id: "a15", timestamp: "2026-03-20 09:15:00", actor: "Dr. Kim", actorRole: "Radiologist", action: "AI overlay activated on mammogram", category: "clinical", severity: "info", resource: "AI/Overlay/DICOM-9921", ipAddress: "10.0.2.18", details: "CAD system activated — detected 2 regions of interest, BI-RADS assessment generated", outcome: "success" },
];

const severityConfig: Record<Severity, { icon: typeof Info; color: string; bg: string }> = {
  info: { icon: Info, color: "text-blue-600", bg: "bg-blue-50 border-blue-200" },
  warning: { icon: AlertTriangle, color: "text-amber-600", bg: "bg-amber-50 border-amber-200" },
  critical: { icon: Shield, color: "text-red-600", bg: "bg-red-50 border-red-200" },
  success: { icon: CheckCircle, color: "text-green-600", bg: "bg-green-50 border-green-200" },
};

const categoryLabels: Record<Category, string> = {
  authentication: "Authentication",
  data_access: "Data Access",
  consent: "Consent",
  export: "Export",
  system: "System",
  clinical: "Clinical",
  sharing: "Sharing",
};

export default function AuditLogPage() {
  const [searchQuery, setSearchQuery] = useState("");
  const [severityFilter, setSeverityFilter] = useState<Severity | "all">("all");
  const [categoryFilter, setCategoryFilter] = useState<Category | "all">("all");
  const [expandedId, setExpandedId] = useState<string | null>(null);

  const filtered = useMemo(() => {
    return AUDIT_LOG.filter(e => {
      if (severityFilter !== "all" && e.severity !== severityFilter) return false;
      if (categoryFilter !== "all" && e.category !== categoryFilter) return false;
      if (searchQuery) {
        const q = searchQuery.toLowerCase();
        return e.action.toLowerCase().includes(q) || e.actor.toLowerCase().includes(q) || e.details.toLowerCase().includes(q);
      }
      return true;
    });
  }, [searchQuery, severityFilter, categoryFilter]);

  const stats = useMemo(() => ({
    total: AUDIT_LOG.length,
    critical: AUDIT_LOG.filter(e => e.severity === "critical").length,
    denied: AUDIT_LOG.filter(e => e.outcome === "denied").length,
    uniqueActors: new Set(AUDIT_LOG.map(e => e.actor)).size,
    todayEvents: AUDIT_LOG.filter(e => e.timestamp.startsWith("2026-03-22")).length,
  }), []);

  return (
    <div className="container mx-auto px-4 py-8">
      <div className="max-w-6xl mx-auto">
        <div className="mb-6">
          <h1 className="text-2xl font-bold flex items-center gap-2">
            <ScrollText className="h-6 w-6 text-slate-600" />
            HIPAA Audit Trail
          </h1>
          <p className="text-sm text-gray-500 mt-1">
            Comprehensive access logging, consent tracking, and security event monitoring per 45 CFR § 164.312(b)
          </p>
        </div>

        {/* Stats */}
        <div className="grid grid-cols-5 gap-3 mb-6">
          <div className="p-3 bg-white rounded-lg border border-gray-200 text-center">
            <div className="text-2xl font-bold text-gray-900">{stats.total}</div>
            <div className="text-xs text-gray-500">Total Events</div>
          </div>
          <div className="p-3 bg-white rounded-lg border border-gray-200 text-center">
            <div className="text-2xl font-bold text-blue-600">{stats.todayEvents}</div>
            <div className="text-xs text-gray-500">Today</div>
          </div>
          <div className="p-3 bg-white rounded-lg border border-gray-200 text-center">
            <div className="text-2xl font-bold text-red-600">{stats.critical}</div>
            <div className="text-xs text-gray-500">Critical</div>
          </div>
          <div className="p-3 bg-white rounded-lg border border-gray-200 text-center">
            <div className="text-2xl font-bold text-amber-600">{stats.denied}</div>
            <div className="text-xs text-gray-500">Denied</div>
          </div>
          <div className="p-3 bg-white rounded-lg border border-gray-200 text-center">
            <div className="text-2xl font-bold text-purple-600">{stats.uniqueActors}</div>
            <div className="text-xs text-gray-500">Unique Actors</div>
          </div>
        </div>

        {/* Filters */}
        <div className="flex items-center gap-3 mb-4">
          <div className="flex-1 relative">
            <Search className="absolute left-3 top-1/2 -translate-y-1/2 h-4 w-4 text-gray-400" />
            <input type="text" value={searchQuery} onChange={e => setSearchQuery(e.target.value)}
              placeholder="Search actions, actors, details..."
              className="w-full pl-9 pr-4 py-2 border border-gray-200 rounded-lg text-sm focus:outline-none focus:border-blue-400" />
          </div>
          <select value={severityFilter} onChange={e => setSeverityFilter(e.target.value as Severity | "all")}
            className="bg-white border border-gray-200 rounded-lg px-3 py-2 text-sm focus:outline-none">
            <option value="all">All Severities</option>
            <option value="info">Info</option>
            <option value="warning">Warning</option>
            <option value="critical">Critical</option>
            <option value="success">Success</option>
          </select>
          <select value={categoryFilter} onChange={e => setCategoryFilter(e.target.value as Category | "all")}
            className="bg-white border border-gray-200 rounded-lg px-3 py-2 text-sm focus:outline-none">
            <option value="all">All Categories</option>
            {Object.entries(categoryLabels).map(([k, v]) => <option key={k} value={k}>{v}</option>)}
          </select>
          <button className="px-3 py-2 bg-white border border-gray-200 rounded-lg text-sm hover:bg-gray-50 flex items-center gap-1.5">
            <Download className="h-3.5 w-3.5" /> Export
          </button>
        </div>

        <div className="grid grid-cols-12 gap-6">
          {/* Log entries */}
          <div className="col-span-8">
            <div className="space-y-2">
              {filtered.map(entry => {
                const sev = severityConfig[entry.severity];
                const Icon = sev.icon;
                const isExpanded = expandedId === entry.id;
                return (
                  <div key={entry.id}
                    onClick={() => setExpandedId(isExpanded ? null : entry.id)}
                    className={`p-3 bg-white rounded-lg border border-gray-200 cursor-pointer hover:border-gray-300 transition-colors ${entry.outcome === "denied" ? "border-l-4 border-l-red-400" : entry.severity === "critical" ? "border-l-4 border-l-red-400" : ""}`}>
                    <div className="flex items-start gap-3">
                      <div className={`p-1.5 rounded ${sev.bg} border`}>
                        <Icon className={`h-3.5 w-3.5 ${sev.color}`} />
                      </div>
                      <div className="flex-1 min-w-0">
                        <div className="flex items-center gap-2 mb-0.5">
                          <span className="text-sm font-medium">{entry.action}</span>
                          {entry.outcome === "denied" && (
                            <span className="text-[10px] px-1.5 py-0.5 bg-red-100 text-red-700 rounded-full">DENIED</span>
                          )}
                          {entry.outcome === "failure" && (
                            <span className="text-[10px] px-1.5 py-0.5 bg-orange-100 text-orange-700 rounded-full">FAILED</span>
                          )}
                        </div>
                        <div className="flex items-center gap-3 text-[10px] text-gray-500">
                          <span className="flex items-center gap-1"><User className="h-2.5 w-2.5" /> {entry.actor} ({entry.actorRole})</span>
                          <span className="flex items-center gap-1"><Clock className="h-2.5 w-2.5" /> {entry.timestamp}</span>
                          <span className="px-1.5 py-0.5 bg-gray-100 rounded">{categoryLabels[entry.category]}</span>
                        </div>
                      </div>
                    </div>

                    {isExpanded && (
                      <div className="mt-3 pt-3 border-t border-gray-100 space-y-2">
                        <div className="grid grid-cols-2 gap-2 text-xs">
                          <div className="p-2 bg-gray-50 rounded">
                            <span className="text-gray-500">Resource:</span>
                            <span className="ml-1 font-mono text-gray-700">{entry.resource}</span>
                          </div>
                          <div className="p-2 bg-gray-50 rounded">
                            <span className="text-gray-500">IP Address:</span>
                            <span className="ml-1 font-mono text-gray-700">{entry.ipAddress}</span>
                          </div>
                        </div>
                        <div className="p-2 bg-gray-50 rounded text-xs">
                          <span className="text-gray-500">Details:</span>
                          <span className="ml-1 text-gray-700">{entry.details}</span>
                        </div>
                      </div>
                    )}
                  </div>
                );
              })}
            </div>
          </div>

          {/* Sidebar */}
          <div className="col-span-4 space-y-4">
            {/* Activity by category */}
            <div className="p-4 bg-white rounded-lg border border-gray-200">
              <h4 className="text-xs font-semibold text-gray-600 uppercase mb-3">Events by Category</h4>
              <div className="space-y-2">
                {Object.entries(categoryLabels).map(([key, label]) => {
                  const count = AUDIT_LOG.filter(e => e.category === key).length;
                  const pct = Math.round((count / AUDIT_LOG.length) * 100);
                  return (
                    <div key={key} className="text-xs">
                      <div className="flex justify-between mb-0.5">
                        <span className="text-gray-600">{label}</span>
                        <span className="font-mono text-gray-500">{count}</span>
                      </div>
                      <div className="h-1.5 bg-gray-100 rounded-full overflow-hidden">
                        <div className="h-full bg-blue-500 rounded-full" style={{ width: `${pct}%` }} />
                      </div>
                    </div>
                  );
                })}
              </div>
            </div>

            {/* Compliance status */}
            <div className="p-4 bg-white rounded-lg border border-gray-200">
              <h4 className="text-xs font-semibold text-gray-600 uppercase mb-3">Compliance Status</h4>
              <div className="space-y-2 text-xs">
                <div className="flex justify-between p-2 bg-green-50 border border-green-200 rounded">
                  <span>45 CFR § 164.312(b)</span>
                  <span className="text-green-700 font-medium flex items-center gap-1">Compliant <CheckCircle className="h-3 w-3" /></span>
                </div>
                <div className="flex justify-between p-2 bg-green-50 border border-green-200 rounded">
                  <span>Access Controls</span>
                  <span className="text-green-700 font-medium flex items-center gap-1">Active <CheckCircle className="h-3 w-3" /></span>
                </div>
                <div className="flex justify-between p-2 bg-green-50 border border-green-200 rounded">
                  <span>Audit Retention</span>
                  <span className="text-green-700 font-medium flex items-center gap-1">6 years <CheckCircle className="h-3 w-3" /></span>
                </div>
                <div className="flex justify-between p-2 bg-amber-50 border border-amber-200 rounded">
                  <span>Failed Logins (24h)</span>
                  <span className="text-amber-700 font-medium">3 attempts</span>
                </div>
              </div>
            </div>

            <AIInsightsPanel
              feature="HIPAA Audit Trail"
              prompt={`Analyze the HIPAA audit trail with ${stats.total} events:
- Critical events: ${stats.critical}
- Denied access attempts: ${stats.denied}
- Unique actors: ${stats.uniqueActors}
- Today's activity: ${stats.todayEvents} events

Key events requiring attention:
${AUDIT_LOG.filter(e => e.severity === "critical" || e.outcome === "denied").map(e => `- ${e.timestamp}: ${e.action} by ${e.actor} — ${e.details} [${e.outcome}]`).join("\n")}

Provide:
1. SECURITY THREAT ASSESSMENT: analyze failed logins, denied actions, and external IP access patterns
2. MINIMUM NECESSARY COMPLIANCE: verify that data access follows the minimum necessary standard per HIPAA
3. CONSENT INTEGRITY: review consent changes and verify proper documentation
4. ANOMALY DETECTION: identify any unusual access patterns (off-hours, bulk exports, role mismatches)
5. RECOMMENDATIONS: specific actionable steps to improve security posture and audit completeness`}
            />
          </div>
        </div>
      </div>
    </div>
  );
}
