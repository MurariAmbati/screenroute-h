// made by murari ambati
"use client";

import { useState, useMemo, ReactNode } from "react";
import { AIInsightsPanel } from "@/components/ai-insights-panel";
import {
  Lock, FileText, Upload, Download, Trash2, Search, Shield,
  Eye, FolderOpen, Clock, Filter, ChevronDown, Plus, X,
  ScanLine, FlaskConical, Dna, ClipboardPen, ClipboardList, Hospital, BookOpen, Check,
} from "lucide-react";

type DocCategory = "imaging" | "labs" | "genetics" | "consents" | "referrals" | "insurance" | "personal";

interface VaultDoc {
  id: string;
  name: string;
  category: DocCategory;
  size: string;
  uploadedAt: string;
  expiresAt?: string;
  accessLog: { who: string; when: string; action: string }[];
  encrypted: boolean;
  tags: string[];
}

const CATEGORIES: { key: DocCategory; label: string; color: string; icon: ReactNode }[] = [
  { key: "imaging", label: "Imaging Reports", color: "bg-blue-100 text-blue-700", icon: <ScanLine className="h-4 w-4" /> },
  { key: "labs", label: "Lab Results", color: "bg-green-100 text-green-700", icon: <FlaskConical className="h-4 w-4" /> },
  { key: "genetics", label: "Genetic Tests", color: "bg-purple-100 text-purple-700", icon: <Dna className="h-4 w-4" /> },
  { key: "consents", label: "Consent Forms", color: "bg-amber-100 text-amber-700", icon: <ClipboardPen className="h-4 w-4" /> },
  { key: "referrals", label: "Referrals", color: "bg-cyan-100 text-cyan-700", icon: <ClipboardList className="h-4 w-4" /> },
  { key: "insurance", label: "Insurance", color: "bg-orange-100 text-orange-700", icon: <Hospital className="h-4 w-4" /> },
  { key: "personal", label: "Personal Notes", color: "bg-pink-100 text-pink-700", icon: <BookOpen className="h-4 w-4" /> },
];

const DOCUMENTS: VaultDoc[] = [
  { id: "d1", name: "Bilateral Mammogram Report — 2026-02-15.pdf", category: "imaging", size: "2.4 MB", uploadedAt: "2026-02-16", encrypted: true, tags: ["BI-RADS 2", "annual screening"], accessLog: [{ who: "Dr. Chen", when: "2026-02-17", action: "viewed" }, { who: "Patient", when: "2026-02-16", action: "uploaded" }] },
  { id: "d2", name: "Breast MRI — Contrast Enhanced.dcm", category: "imaging", size: "156 MB", uploadedAt: "2025-11-03", encrypted: true, tags: ["MRI", "high-risk protocol"], accessLog: [{ who: "Dr. Rodriguez", when: "2025-11-05", action: "downloaded" }] },
  { id: "d3", name: "BRCA1/2 Panel Results — Invitae.pdf", category: "genetics", size: "340 KB", uploadedAt: "2025-09-12", encrypted: true, tags: ["BRCA2+", "pathogenic variant"], accessLog: [{ who: "Genetic Counselor", when: "2025-09-14", action: "viewed" }, { who: "Dr. Chen", when: "2025-09-15", action: "viewed" }] },
  { id: "d4", name: "Polygenic Risk Score Report.pdf", category: "genetics", size: "128 KB", uploadedAt: "2025-09-12", encrypted: true, tags: ["PRS", "95th percentile"], accessLog: [{ who: "Patient", when: "2025-09-12", action: "uploaded" }] },
  { id: "d5", name: "CBC + Metabolic Panel.pdf", category: "labs", size: "89 KB", uploadedAt: "2026-03-01", encrypted: true, tags: ["routine labs", "normal"], accessLog: [{ who: "Lab System", when: "2026-03-01", action: "auto-imported" }] },
  { id: "d6", name: "Informed Consent — Clinical Trial NCT0491.pdf", category: "consents", size: "1.1 MB", uploadedAt: "2026-01-10", expiresAt: "2027-01-10", encrypted: true, tags: ["trial consent", "signed"], accessLog: [{ who: "Patient", when: "2026-01-10", action: "signed" }] },
  { id: "d7", name: "Referral to Breast Surgery — Dr. Patel.pdf", category: "referrals", size: "67 KB", uploadedAt: "2025-10-20", encrypted: true, tags: ["surgical consult", "BRCA2+"], accessLog: [{ who: "Dr. Chen", when: "2025-10-20", action: "created" }] },
  { id: "d8", name: "Prior Authorization — Breast MRI 2026.pdf", category: "insurance", size: "210 KB", uploadedAt: "2026-02-01", expiresAt: "2026-08-01", encrypted: true, tags: ["approved", "high-risk screening"], accessLog: [{ who: "Insurance Portal", when: "2026-02-03", action: "approved" }] },
  { id: "d9", name: "Personal Health Diary — Feb 2026.txt", category: "personal", size: "12 KB", uploadedAt: "2026-02-28", encrypted: true, tags: ["symptom diary", "anxiety notes"], accessLog: [{ who: "Patient", when: "2026-02-28", action: "created" }] },
  { id: "d10", name: "Ultrasound Findings — Right Breast.pdf", category: "imaging", size: "890 KB", uploadedAt: "2025-12-11", encrypted: true, tags: ["BI-RADS 3", "follow-up required"], accessLog: [{ who: "Dr. Kim", when: "2025-12-12", action: "reviewed" }] },
];

export default function VaultPage() {
  const [searchQuery, setSearchQuery] = useState("");
  const [selectedCategory, setSelectedCategory] = useState<DocCategory | "all">("all");
  const [selectedDoc, setSelectedDoc] = useState<VaultDoc | null>(null);
  const [showUpload, setShowUpload] = useState(false);
  const [showAccessLog, setShowAccessLog] = useState(false);

  const filteredDocs = useMemo(() => {
    return DOCUMENTS.filter(d => {
      if (selectedCategory !== "all" && d.category !== selectedCategory) return false;
      if (searchQuery) {
        const q = searchQuery.toLowerCase();
        return d.name.toLowerCase().includes(q) || d.tags.some(t => t.includes(q));
      }
      return true;
    });
  }, [searchQuery, selectedCategory]);

  const totalSize = DOCUMENTS.reduce((acc, d) => {
    const num = parseFloat(d.size);
    const unit = d.size.includes("MB") ? 1024 : d.size.includes("GB") ? 1024 * 1024 : 1;
    return acc + num * unit;
  }, 0);

  const catInfo = (cat: DocCategory) => CATEGORIES.find(c => c.key === cat)!;

  return (
    <div className="container mx-auto px-4 py-8">
      <div className="max-w-6xl mx-auto">
        {/* Header */}
        <div className="mb-6">
          <h1 className="text-2xl font-bold flex items-center gap-2">
            <Lock className="h-6 w-6 text-indigo-600" />
            Secure Document Vault
          </h1>
          <p className="text-sm text-gray-500 mt-1">
            HIPAA-compliant encrypted storage for medical records, imaging reports, genetic results, and personal health documents
          </p>
        </div>

        {/* Stats */}
        <div className="grid grid-cols-5 gap-3 mb-6">
          <div className="p-3 bg-white rounded-lg border border-gray-200 text-center">
            <div className="text-2xl font-bold text-indigo-600">{DOCUMENTS.length}</div>
            <div className="text-xs text-gray-500">Documents</div>
          </div>
          <div className="p-3 bg-white rounded-lg border border-gray-200 text-center">
            <div className="text-2xl font-bold text-blue-600">{(totalSize / 1024).toFixed(0)} MB</div>
            <div className="text-xs text-gray-500">Total Size</div>
          </div>
          <div className="p-3 bg-white rounded-lg border border-gray-200 text-center">
            <div className="text-2xl font-bold text-green-600">{DOCUMENTS.filter(d => d.encrypted).length}</div>
            <div className="text-xs text-gray-500">AES-256 Encrypted</div>
          </div>
          <div className="p-3 bg-white rounded-lg border border-gray-200 text-center">
            <div className="text-2xl font-bold text-amber-600">{DOCUMENTS.filter(d => d.expiresAt).length}</div>
            <div className="text-xs text-gray-500">Expiring Soon</div>
          </div>
          <div className="p-3 bg-white rounded-lg border border-gray-200 text-center">
            <div className="text-2xl font-bold text-purple-600">{DOCUMENTS.flatMap(d => d.accessLog).length}</div>
            <div className="text-xs text-gray-500">Access Events</div>
          </div>
        </div>

        {/* Toolbar */}
        <div className="flex items-center gap-3 mb-4">
          <div className="flex-1 relative">
            <Search className="absolute left-3 top-1/2 -translate-y-1/2 h-4 w-4 text-gray-400" />
            <input
              type="text"
              value={searchQuery}
              onChange={e => setSearchQuery(e.target.value)}
              placeholder="Search documents, tags..."
              className="w-full pl-9 pr-4 py-2 border border-gray-200 rounded-lg text-sm focus:outline-none focus:border-indigo-400"
            />
          </div>
          <div className="relative">
            <select value={selectedCategory} onChange={e => setSelectedCategory(e.target.value as DocCategory | "all")}
              className="appearance-none bg-white border border-gray-200 rounded-lg px-3 py-2 pr-8 text-sm focus:outline-none">
              <option value="all">All Categories</option>
              {CATEGORIES.map(c => <option key={c.key} value={c.key}>{c.icon} {c.label}</option>)}
            </select>
            <Filter className="absolute right-2.5 top-1/2 -translate-y-1/2 h-3.5 w-3.5 text-gray-400 pointer-events-none" />
          </div>
          <button onClick={() => setShowUpload(!showUpload)}
            className="px-4 py-2 bg-indigo-600 text-white text-sm rounded-lg hover:bg-indigo-700 flex items-center gap-1.5">
            <Upload className="h-3.5 w-3.5" /> Upload
          </button>
        </div>

        {/* Upload area */}
        {showUpload && (
          <div className="mb-4 p-6 border-2 border-dashed border-indigo-300 rounded-xl bg-indigo-50 text-center">
            <Upload className="h-8 w-8 text-indigo-400 mx-auto mb-2" />
            <p className="text-sm text-indigo-700 mb-1">Drag & drop files or click to browse</p>
            <p className="text-xs text-indigo-500">PDF, DICOM, PNG, JPG up to 500 MB — AES-256 encrypted at rest</p>
            <div className="flex justify-center gap-2 mt-3">
              {CATEGORIES.map(c => (
                <span key={c.key} className={`text-[10px] px-2 py-0.5 rounded-full ${c.color}`}>{c.icon} {c.label}</span>
              ))}
            </div>
          </div>
        )}

        <div className="grid grid-cols-12 gap-6">
          {/* Document list */}
          <div className="col-span-8">
            <div className="space-y-2">
              {filteredDocs.map(doc => {
                const cat = catInfo(doc.category);
                const isSelected = selectedDoc?.id === doc.id;
                return (
                  <div key={doc.id}
                    onClick={() => setSelectedDoc(isSelected ? null : doc)}
                    className={`p-3 bg-white rounded-lg border cursor-pointer transition-colors ${isSelected ? "border-indigo-400 ring-1 ring-indigo-200" : "border-gray-200 hover:border-gray-300"}`}>
                    <div className="flex items-start gap-3">
                      <div className="text-lg mt-0.5">{cat.icon}</div>
                      <div className="flex-1 min-w-0">
                        <div className="flex items-center gap-2 mb-1">
                          <h4 className="text-sm font-medium truncate">{doc.name}</h4>
                          {doc.encrypted && <Lock className="h-3 w-3 text-green-600 flex-shrink-0" />}
                        </div>
                        <div className="flex items-center gap-3 text-[10px] text-gray-500">
                          <span className={`px-1.5 py-0.5 rounded ${cat.color}`}>{cat.label}</span>
                          <span>{doc.size}</span>
                          <span>Uploaded {doc.uploadedAt}</span>
                          {doc.expiresAt && <span className="text-amber-600">Expires {doc.expiresAt}</span>}
                        </div>
                        <div className="flex gap-1 mt-1.5">
                          {doc.tags.map(t => (
                            <span key={t} className="text-[10px] px-1.5 py-0.5 bg-gray-100 rounded text-gray-600">{t}</span>
                          ))}
                        </div>
                      </div>
                      <div className="flex gap-1">
                        <button className="p-1.5 hover:bg-gray-100 rounded text-gray-400 hover:text-gray-600" title="View">
                          <Eye className="h-3.5 w-3.5" />
                        </button>
                        <button className="p-1.5 hover:bg-gray-100 rounded text-gray-400 hover:text-gray-600" title="Download">
                          <Download className="h-3.5 w-3.5" />
                        </button>
                      </div>
                    </div>

                    {/* Expanded detail */}
                    {isSelected && (
                      <div className="mt-3 pt-3 border-t border-gray-100">
                        <div className="flex items-center justify-between mb-2">
                          <h5 className="text-xs font-semibold text-gray-600 uppercase flex items-center gap-1">
                            <Clock className="h-3 w-3" /> Access Log
                          </h5>
                          <span className="text-[10px] text-gray-400">{doc.accessLog.length} events</span>
                        </div>
                        <div className="space-y-1">
                          {doc.accessLog.map((log, i) => (
                            <div key={i} className="flex items-center justify-between text-[10px] p-1.5 bg-gray-50 rounded">
                              <span className="font-medium text-gray-700">{log.who}</span>
                              <span className="text-gray-500">{log.action} — {log.when}</span>
                            </div>
                          ))}
                        </div>
                        <div className="flex gap-2 mt-3">
                          <button className="flex-1 py-1.5 text-xs bg-indigo-600 text-white rounded hover:bg-indigo-700 flex items-center justify-center gap-1">
                            <Download className="h-3 w-3" /> Download
                          </button>
                          <button className="flex-1 py-1.5 text-xs bg-white border border-gray-200 rounded hover:bg-gray-50 flex items-center justify-center gap-1">
                            <Eye className="h-3 w-3" /> Preview
                          </button>
                          <button className="py-1.5 px-3 text-xs bg-white border border-red-200 text-red-600 rounded hover:bg-red-50 flex items-center justify-center gap-1">
                            <Trash2 className="h-3 w-3" /> Delete
                          </button>
                        </div>
                      </div>
                    )}
                  </div>
                );
              })}
              {filteredDocs.length === 0 && (
                <div className="p-8 text-center text-gray-500 text-sm">No documents match your search.</div>
              )}
            </div>
          </div>

          {/* Sidebar */}
          <div className="col-span-4 space-y-4">
            {/* Category breakdown */}
            <div className="p-4 bg-white rounded-lg border border-gray-200">
              <h4 className="text-xs font-semibold text-gray-600 uppercase mb-3 flex items-center gap-1">
                <FolderOpen className="h-3.5 w-3.5" /> Categories
              </h4>
              <div className="space-y-2">
                {CATEGORIES.map(cat => {
                  const count = DOCUMENTS.filter(d => d.category === cat.key).length;
                  return (
                    <button key={cat.key} onClick={() => setSelectedCategory(selectedCategory === cat.key ? "all" : cat.key)}
                      className={`w-full flex items-center justify-between p-2 rounded text-xs transition-colors ${selectedCategory === cat.key ? "bg-indigo-50 border border-indigo-200" : "hover:bg-gray-50"}`}>
                      <span className="flex items-center gap-2">{cat.icon} {cat.label}</span>
                      <span className="font-mono text-gray-500">{count}</span>
                    </button>
                  );
                })}
              </div>
            </div>

            {/* Security status */}
            <div className="p-4 bg-white rounded-lg border border-gray-200">
              <h4 className="text-xs font-semibold text-gray-600 uppercase mb-3 flex items-center gap-1">
                <Shield className="h-3.5 w-3.5" /> Security
              </h4>
              <div className="space-y-2 text-xs">
                <div className="flex justify-between p-2 bg-green-50 border border-green-200 rounded">
                  <span>Encryption</span>
                  <span className="text-green-700 font-medium flex items-center gap-1">AES-256 <Check className="h-3 w-3" /></span>
                </div>
                <div className="flex justify-between p-2 bg-green-50 border border-green-200 rounded">
                  <span>HIPAA Compliant</span>
                  <span className="text-green-700 font-medium flex items-center gap-1">Yes <Check className="h-3 w-3" /></span>
                </div>
                <div className="flex justify-between p-2 bg-green-50 border border-green-200 rounded">
                  <span>Access Logging</span>
                  <span className="text-green-700 font-medium flex items-center gap-1">Active <Check className="h-3 w-3" /></span>
                </div>
                <div className="flex justify-between p-2 bg-blue-50 border border-blue-200 rounded">
                  <span>Last Backup</span>
                  <span className="text-blue-700 font-medium">2 hours ago</span>
                </div>
              </div>
            </div>

            <AIInsightsPanel
              feature="Secure Document Vault"
              prompt={`Analyze the patient's document vault with ${DOCUMENTS.length} encrypted documents across ${CATEGORIES.length} categories.

Document inventory: ${CATEGORIES.map(c => `${c.label}: ${DOCUMENTS.filter(d => d.category === c.key).length}`).join(", ")}
Total access events: ${DOCUMENTS.flatMap(d => d.accessLog).length}
Documents with expiration: ${DOCUMENTS.filter(d => d.expiresAt).map(d => `${d.name} expires ${d.expiresAt}`).join("; ")}

Provide:
1. DOCUMENT COMPLETENESS: identify any gaps in the medical record (missing imaging, missing follow-up reports, outdated records)
2. ACCESS PATTERN ANALYSIS: review access logs for anomalies, ensure minimum necessary principle
3. EXPIRING DOCUMENTS: flag documents/consents approaching expiration and recommend renewal actions
4. CARE CONTINUITY: assess whether records span all necessary specialties for comprehensive breast cancer screening
5. HIPAA AUDIT READINESS: evaluate logging completeness and recommend any additional security measures`}
            />
          </div>
        </div>
      </div>
    </div>
  );
}
