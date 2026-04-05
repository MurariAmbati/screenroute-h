// made by murari ambati
"use client";

import { useState, useMemo } from "react";
import { AIInsightsPanel } from "@/components/ai-insights-panel";

interface OmopRecord {
  person_id: number;
  concept_name: string;
  concept_id: number;
  domain: string;
  vocabulary: string;
  start_date: string;
  value?: string;
  source_system: string;
}

const DEMO_RECORDS: OmopRecord[] = [
  { person_id: 1001, concept_name: "Screening mammography bilateral", concept_id: 4324693, domain: "Procedure", vocabulary: "SNOMED", start_date: "2024-01-15", source_system: "EHR" },
  { person_id: 1001, concept_name: "Breast density category C", concept_id: 36203660, domain: "Observation", vocabulary: "SNOMED", start_date: "2024-01-15", value: "Heterogeneous", source_system: "EHR" },
  { person_id: 1001, concept_name: "BI-RADS assessment", concept_id: 40771382, domain: "Measurement", vocabulary: "LOINC", start_date: "2024-01-15", value: "2", source_system: "Radiology" },
  { person_id: 1001, concept_name: "Breast cancer risk assessment", concept_id: 4058286, domain: "Observation", vocabulary: "SNOMED", start_date: "2023-11-01", value: "18.5% lifetime", source_system: "EHR" },
  { person_id: 1002, concept_name: "Core needle biopsy of breast", concept_id: 4265564, domain: "Procedure", vocabulary: "SNOMED", start_date: "2024-02-20", source_system: "Pathology" },
  { person_id: 1002, concept_name: "Tamoxifen 20mg tablet", concept_id: 1436678, domain: "Drug", vocabulary: "RxNorm", start_date: "2024-03-01", value: "20mg daily", source_system: "Pharmacy" },
  { person_id: 1002, concept_name: "CHEK2 gene mutation", concept_id: 37110450, domain: "Observation", vocabulary: "SNOMED", start_date: "2023-12-15", value: "c.1100delC pathogenic", source_system: "Genetics" },
  { person_id: 1003, concept_name: "Diagnostic mammography", concept_id: 4035861, domain: "Procedure", vocabulary: "SNOMED", start_date: "2024-02-10", source_system: "Radiology" },
  { person_id: 1003, concept_name: "Breast MRI with contrast", concept_id: 4013636, domain: "Procedure", vocabulary: "SNOMED", start_date: "2024-03-01", source_system: "Radiology" },
  { person_id: 1003, concept_name: "Atypical ductal hyperplasia", concept_id: 4247120, domain: "Condition", vocabulary: "SNOMED", start_date: "2024-02-25", source_system: "Pathology" },
  { person_id: 1004, concept_name: "Screening mammography bilateral", concept_id: 4324693, domain: "Procedure", vocabulary: "SNOMED", start_date: "2024-01-20", source_system: "EHR" },
  { person_id: 1004, concept_name: "BI-RADS assessment", concept_id: 40771382, domain: "Measurement", vocabulary: "LOINC", start_date: "2024-01-20", value: "1", source_system: "Radiology" },
];

const domainColors: Record<string, string> = {
  Procedure: "bg-blue-50 text-blue-600 border-blue-200",
  Observation: "bg-green-50 text-green-600 border-green-200",
  Measurement: "bg-purple-50 text-purple-600 border-purple-200",
  Condition: "bg-red-50 text-red-600 border-red-200",
  Drug: "bg-orange-50 text-orange-600 border-orange-200",
};

const vocabColors: Record<string, string> = {
  SNOMED: "bg-cyan-900 text-cyan-300",
  LOINC: "bg-yellow-100 text-yellow-300",
  RxNorm: "bg-pink-900 text-pink-300",
  ICD10CM: "bg-indigo-100 text-indigo-300",
  CPT4: "bg-teal-900 text-teal-300",
};

export default function OmopExplorer() {
  const [records] = useState<OmopRecord[]>(DEMO_RECORDS);
  const [searchTerm, setSearchTerm] = useState("");
  const [domainFilter, setDomainFilter] = useState<string>("all");
  const [vocabFilter, setVocabFilter] = useState<string>("all");
  const [selectedPatient, setSelectedPatient] = useState<number | null>(null);

  const domains = useMemo(() => [...new Set(records.map((r) => r.domain))], [records]);
  const vocabs = useMemo(() => [...new Set(records.map((r) => r.vocabulary))], [records]);
  const patients = useMemo(() => [...new Set(records.map((r) => r.person_id))].sort(), [records]);

  const filtered = useMemo(() => {
    return records.filter((r) => {
      if (domainFilter !== "all" && r.domain !== domainFilter) return false;
      if (vocabFilter !== "all" && r.vocabulary !== vocabFilter) return false;
      if (selectedPatient !== null && r.person_id !== selectedPatient) return false;
      if (searchTerm) {
        const term = searchTerm.toLowerCase();
        return (
          r.concept_name.toLowerCase().includes(term) ||
          r.concept_id.toString().includes(term) ||
          (r.value && r.value.toLowerCase().includes(term))
        );
      }
      return true;
    });
  }, [records, domainFilter, vocabFilter, selectedPatient, searchTerm]);

  const domainStats = useMemo(() => {
    const stats: Record<string, number> = {};
    records.forEach((r) => {
      stats[r.domain] = (stats[r.domain] || 0) + 1;
    });
    return stats;
  }, [records]);

  return (
    <div className="container mx-auto px-4 py-8">
      <div className="max-w-7xl mx-auto">
        <div className="flex items-center justify-between mb-6">
          <div>
            <h1 className="text-2xl font-bold">OMOP Data Explorer</h1>
            <p className="text-gray-500 text-sm">
              Browse and query OMOP CDM v5.4 standardized clinical data
            </p>
          </div>
          <div className="flex items-center gap-2 text-xs text-gray-500">
            <span className="px-2 py-1 bg-gray-100 rounded">CDM v5.4</span>
            <span className="px-2 py-1 bg-gray-100 rounded">{records.length} records</span>
            <span className="px-2 py-1 bg-gray-100 rounded">{patients.length} patients</span>
          </div>
        </div>

        {/* Domain stats */}
        <div className="grid grid-cols-5 gap-3 mb-6">
          {Object.entries(domainStats).map(([domain, count]) => (
            <div
              key={domain}
              onClick={() => setDomainFilter(domainFilter === domain ? "all" : domain)}
              className={`p-3 rounded-lg border cursor-pointer transition-colors ${
                domainFilter === domain
                  ? domainColors[domain]
                  : "bg-white border-gray-200 hover:border-gray-400"
              }`}
            >
              <div className="text-xl font-bold">{count}</div>
              <div className="text-xs text-gray-500">{domain}</div>
            </div>
          ))}
        </div>

        {/* Filters */}
        <div className="flex gap-3 mb-4">
          <input
            type="text"
            placeholder="Search concepts..."
            value={searchTerm}
            onChange={(e) => setSearchTerm(e.target.value)}
            className="flex-1 max-w-sm bg-white border border-gray-200 rounded-lg px-3 py-2 text-sm placeholder-gray-400"
          />
          <select
            value={vocabFilter}
            onChange={(e) => setVocabFilter(e.target.value)}
            className="bg-white border border-gray-200 rounded-lg px-3 py-2 text-sm"
          >
            <option value="all">All Vocabularies</option>
            {vocabs.map((v) => (
              <option key={v} value={v}>{v}</option>
            ))}
          </select>
          <select
            value={selectedPatient === null ? "all" : selectedPatient.toString()}
            onChange={(e) => setSelectedPatient(e.target.value === "all" ? null : parseInt(e.target.value))}
            className="bg-white border border-gray-200 rounded-lg px-3 py-2 text-sm"
          >
            <option value="all">All Patients</option>
            {patients.map((p) => (
              <option key={p} value={p}>Person {p}</option>
            ))}
          </select>
        </div>

        {/* Records table */}
        <div className="bg-white rounded-lg border border-gray-200 overflow-hidden">
          <table className="w-full text-sm">
            <thead>
              <tr className="text-gray-500 text-xs border-b border-gray-200">
                <th className="text-left p-3">Person</th>
                <th className="text-left p-3">Concept</th>
                <th className="text-left p-3">ID</th>
                <th className="text-left p-3">Domain</th>
                <th className="text-left p-3">Vocab</th>
                <th className="text-left p-3">Date</th>
                <th className="text-left p-3">Value</th>
                <th className="text-left p-3">Source</th>
              </tr>
            </thead>
            <tbody>
              {filtered.map((record, idx) => (
                <tr
                  key={idx}
                  className="border-b border-gray-200 hover:bg-gray-50 transition-colors"
                >
                  <td className="p-3 font-mono text-blue-600 text-xs">{record.person_id}</td>
                  <td className="p-3">{record.concept_name}</td>
                  <td className="p-3 font-mono text-gray-500 text-xs">{record.concept_id}</td>
                  <td className="p-3">
                    <span className={`text-[10px] px-1.5 py-0.5 rounded border ${domainColors[record.domain] || "bg-gray-100"}`}>
                      {record.domain}
                    </span>
                  </td>
                  <td className="p-3">
                    <span className={`text-[10px] px-1.5 py-0.5 rounded ${vocabColors[record.vocabulary] || "bg-gray-100"}`}>
                      {record.vocabulary}
                    </span>
                  </td>
                  <td className="p-3 text-xs text-gray-500">{record.start_date}</td>
                  <td className="p-3 text-xs">{record.value || "—"}</td>
                  <td className="p-3 text-xs text-gray-500">{record.source_system}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>

        {filtered.length === 0 && (
          <div className="text-center py-8 text-gray-500 text-sm">
            No records match the current filters.
          </div>
        )}

        <div className="mt-3 text-xs text-gray-500 text-right">
          Showing {filtered.length} of {records.length} records
        </div>

        <div className="mt-6">
          <AIInsightsPanel
            feature="OMOP CDM Explorer"
            prompt="Explain the OMOP Common Data Model and its application to breast cancer screening research. Cover: key OMOP tables relevant to screening (condition_occurrence, procedure_occurrence, measurement, observation), standard concept vocabularies (SNOMED, LOINC, ICD-10, CPT), how to map mammography and biopsy data to OMOP, example cohort definitions for screening populations, and how OHDSI tools (ATLAS, Achilles, CohortDiagnostics) support multi-site observational studies. Include examples of published OMOP-based breast cancer screening studies."
            title="AI OMOP Data Guide"
          />
        </div>
      </div>
    </div>
  );
}
