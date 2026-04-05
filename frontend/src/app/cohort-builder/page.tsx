// made by murari ambati
"use client";

import React, { useState, useCallback, useMemo } from "react";
import { X } from "lucide-react";
import { AIInsightsPanel } from "@/components/ai-insights-panel";

// ---------------------------------------------------------------------------
// Types
// ---------------------------------------------------------------------------

type FilterOperator = "=" | "!=" | ">" | "<" | ">=" | "<=" | "in" | "between" | "contains";
type Connector = "AND" | "OR";

interface FilterRule {
  id: string;
  field: string;
  operator: FilterOperator;
  value: string | number | [number, number];
}

interface FilterGroup {
  id: string;
  connector: Connector;
  rules: (FilterRule | FilterGroup)[];
}

interface CohortDefinition {
  name: string;
  description: string;
  filters: FilterGroup;
  estimatedSize: number;
  createdAt: string;
}

interface FieldDefinition {
  name: string;
  label: string;
  type: "numeric" | "categorical" | "boolean" | "date";
  category: string;
  options?: string[];
  range?: [number, number];
  unit?: string;
}

// ---------------------------------------------------------------------------
// Field Catalog
// ---------------------------------------------------------------------------

const FIELD_CATALOG: FieldDefinition[] = [
  // Demographics
  { name: "age", label: "Age", type: "numeric", category: "Demographics", range: [18, 100], unit: "years" },
  { name: "sex", label: "Sex", type: "categorical", category: "Demographics", options: ["Female", "Male"] },
  { name: "race", label: "Race/Ethnicity", type: "categorical", category: "Demographics", options: ["White", "Black", "Hispanic", "Asian", "Other"] },
  { name: "bmi", label: "BMI", type: "numeric", category: "Demographics", range: [15, 60], unit: "kg/m²" },

  // Breast-Specific
  { name: "breast_density", label: "Breast Density", type: "categorical", category: "Breast", options: ["A - Fatty", "B - Scattered", "C - Heterogeneously Dense", "D - Extremely Dense"] },
  { name: "birads", label: "BI-RADS Assessment", type: "categorical", category: "Breast", options: ["0", "1", "2", "3", "4", "5", "6"] },
  { name: "prior_biopsy", label: "Prior Breast Biopsy", type: "boolean", category: "Breast" },
  { name: "prior_biopsy_result", label: "Biopsy Result", type: "categorical", category: "Breast", options: ["Benign", "Atypical Hyperplasia", "LCIS", "DCIS", "Invasive"] },

  // Genetic
  { name: "brca1_status", label: "BRCA1 Status", type: "categorical", category: "Genetics", options: ["Negative", "VUS", "Pathogenic"] },
  { name: "brca2_status", label: "BRCA2 Status", type: "categorical", category: "Genetics", options: ["Negative", "VUS", "Pathogenic"] },
  { name: "polygenic_risk_score", label: "Polygenic Risk Score", type: "numeric", category: "Genetics", range: [0, 100], unit: "percentile" },
  { name: "family_history_1st", label: "1st Degree Family History", type: "boolean", category: "Genetics" },

  // Risk Scores
  { name: "lifetime_risk", label: "Lifetime Risk", type: "numeric", category: "Risk", range: [0, 100], unit: "%" },
  { name: "five_year_risk", label: "5-Year Risk", type: "numeric", category: "Risk", range: [0, 50], unit: "%" },
  { name: "tyrer_cuzick_score", label: "Tyrer-Cuzick Score", type: "numeric", category: "Risk", range: [0, 100], unit: "%" },

  // Screening History
  { name: "last_screening_date", label: "Last Screening Date", type: "date", category: "Screening" },
  { name: "screening_modality", label: "Screening Modality", type: "categorical", category: "Screening", options: ["Mammography", "Tomosynthesis", "MRI", "Ultrasound", "CESM"] },
  { name: "false_positive_history", label: "Prior False Positive", type: "boolean", category: "Screening" },
  { name: "screening_interval_months", label: "Screening Interval", type: "numeric", category: "Screening", range: [6, 60], unit: "months" },

  // Clinical
  { name: "menarche_age", label: "Age at Menarche", type: "numeric", category: "Clinical", range: [8, 18], unit: "years" },
  { name: "hrt_use", label: "HRT Use", type: "categorical", category: "Clinical", options: ["Never", "Past", "Current"] },
  { name: "parity", label: "Parity", type: "numeric", category: "Clinical", range: [0, 10] },

  // Liquid Biopsy
  { name: "ctdna_detected", label: "ctDNA Detected", type: "boolean", category: "Liquid Biopsy" },
  { name: "tumor_fraction", label: "Tumor Fraction", type: "numeric", category: "Liquid Biopsy", range: [0, 100], unit: "%" },
];

const CATEGORIES = [...new Set(FIELD_CATALOG.map((f) => f.category))];

// ---------------------------------------------------------------------------
// Unique ID Generator
// ---------------------------------------------------------------------------

let idCounter = 0;
function uniqueId(): string {
  idCounter += 1;
  return `filter-${idCounter}`;
}

// ---------------------------------------------------------------------------
// Filter Rule Component
// ---------------------------------------------------------------------------

function FilterRuleEditor({
  rule,
  onUpdate,
  onRemove,
}: {
  rule: FilterRule;
  onUpdate: (updated: FilterRule) => void;
  onRemove: () => void;
}) {
  const field = FIELD_CATALOG.find((f) => f.name === rule.field);

  const operators: FilterOperator[] =
    field?.type === "numeric"
      ? ["=", "!=", ">", "<", ">=", "<=", "between"]
      : field?.type === "categorical"
      ? ["=", "!=", "in"]
      : field?.type === "boolean"
      ? ["="]
      : ["=", "!=", ">", "<"];

  return (
    <div className="flex items-center gap-2 rounded-lg bg-gray-100 p-2">
      {/* Field selector */}
      <select
        value={rule.field}
        onChange={(e) => onUpdate({ ...rule, field: e.target.value, value: "" })}
        className="rounded bg-slate-700 px-2 py-1.5 text-sm text-gray-700 border border-slate-600 focus:border-indigo-500 focus:outline-none"
      >
        {CATEGORIES.map((cat) => (
          <optgroup key={cat} label={cat}>
            {FIELD_CATALOG.filter((f) => f.category === cat).map((f) => (
              <option key={f.name} value={f.name}>
                {f.label}
              </option>
            ))}
          </optgroup>
        ))}
      </select>

      {/* Operator */}
      <select
        value={rule.operator}
        onChange={(e) =>
          onUpdate({ ...rule, operator: e.target.value as FilterOperator })
        }
        className="rounded bg-slate-700 px-2 py-1.5 text-sm text-gray-700 border border-slate-600 focus:border-indigo-500 focus:outline-none w-20"
      >
        {operators.map((op) => (
          <option key={op} value={op}>
            {op}
          </option>
        ))}
      </select>

      {/* Value input */}
      {field?.type === "categorical" ? (
        <select
          value={String(rule.value)}
          onChange={(e) => onUpdate({ ...rule, value: e.target.value })}
          className="flex-1 rounded bg-slate-700 px-2 py-1.5 text-sm text-gray-700 border border-slate-600 focus:border-indigo-500 focus:outline-none"
        >
          <option value="">Select...</option>
          {field.options?.map((opt) => (
            <option key={opt} value={opt}>
              {opt}
            </option>
          ))}
        </select>
      ) : field?.type === "boolean" ? (
        <select
          value={String(rule.value)}
          onChange={(e) => onUpdate({ ...rule, value: e.target.value })}
          className="flex-1 rounded bg-slate-700 px-2 py-1.5 text-sm text-gray-700 border border-slate-600 focus:border-indigo-500 focus:outline-none"
        >
          <option value="true">Yes</option>
          <option value="false">No</option>
        </select>
      ) : (
        <input
          type={field?.type === "numeric" ? "number" : "text"}
          value={String(rule.value)}
          onChange={(e) =>
            onUpdate({
              ...rule,
              value:
                field?.type === "numeric"
                  ? Number(e.target.value)
                  : e.target.value,
            })
          }
          placeholder={field?.unit ? `Value (${field.unit})` : "Value"}
          className="flex-1 rounded bg-slate-700 px-2 py-1.5 text-sm text-gray-700 border border-slate-600 focus:border-indigo-500 focus:outline-none placeholder-gray-400"
        />
      )}

      {/* Remove button */}
      <button
        onClick={onRemove}
        className="rounded p-1.5 text-gray-500 hover:text-rose-400 hover:bg-slate-700"
        title="Remove filter"
      >
        <X className="h-4 w-4" />
      </button>
    </div>
  );
}

// ---------------------------------------------------------------------------
// Filter Group Component (Recursive)
// ---------------------------------------------------------------------------

function FilterGroupEditor({
  group,
  onUpdate,
  onRemove,
  depth,
}: {
  group: FilterGroup;
  onUpdate: (updated: FilterGroup) => void;
  onRemove: () => void;
  depth: number;
}) {
  const addRule = () => {
    onUpdate({
      ...group,
      rules: [
        ...group.rules,
        { id: uniqueId(), field: "age", operator: ">=", value: "" } as FilterRule,
      ],
    });
  };

  const addGroup = () => {
    if (depth >= 3) return; // Max nesting depth
    onUpdate({
      ...group,
      rules: [
        ...group.rules,
        {
          id: uniqueId(),
          connector: "AND",
          rules: [{ id: uniqueId(), field: "age", operator: ">=", value: "" } as FilterRule],
        } as FilterGroup,
      ],
    });
  };

  const updateItem = (index: number, updated: FilterRule | FilterGroup) => {
    const newRules = [...group.rules];
    newRules[index] = updated;
    onUpdate({ ...group, rules: newRules });
  };

  const removeItem = (index: number) => {
    onUpdate({ ...group, rules: group.rules.filter((_, i) => i !== index) });
  };

  const borderColor = depth === 0 ? "border-indigo-400" : depth === 1 ? "border-violet-600" : "border-fuchsia-600";

  return (
    <div className={`rounded-xl border-l-4 ${borderColor} bg-gray-50 p-3 space-y-2`}>
      <div className="flex items-center gap-2 mb-2">
        <span className="text-xs text-gray-500">Match</span>
        <select
          value={group.connector}
          onChange={(e) =>
            onUpdate({ ...group, connector: e.target.value as Connector })
          }
          className="rounded bg-slate-700 px-2 py-1 text-sm font-medium text-indigo-300 border border-slate-600"
        >
          <option value="AND">ALL (AND)</option>
          <option value="OR">ANY (OR)</option>
        </select>
        <span className="text-xs text-gray-500">of the following:</span>
        <div className="ml-auto flex gap-1">
          <button
            onClick={addRule}
            className="rounded bg-slate-700 px-2.5 py-1 text-xs text-gray-600 hover:bg-slate-600"
          >
            + Rule
          </button>
          {depth < 3 && (
            <button
              onClick={addGroup}
              className="rounded bg-slate-700 px-2.5 py-1 text-xs text-gray-600 hover:bg-slate-600"
            >
              + Group
            </button>
          )}
          {depth > 0 && (
            <button
              onClick={onRemove}
              className="rounded bg-slate-700 px-2.5 py-1 text-xs text-rose-400 hover:bg-slate-600"
            >
              Remove Group
            </button>
          )}
        </div>
      </div>

      {group.rules.map((item, index) => {
        if ("connector" in item) {
          return (
            <FilterGroupEditor
              key={item.id}
              group={item}
              onUpdate={(updated) => updateItem(index, updated)}
              onRemove={() => removeItem(index)}
              depth={depth + 1}
            />
          );
        }
        return (
          <FilterRuleEditor
            key={item.id}
            rule={item}
            onUpdate={(updated) => updateItem(index, updated)}
            onRemove={() => removeItem(index)}
          />
        );
      })}

      {group.rules.length === 0 && (
        <p className="text-sm text-gray-500 italic py-2">
          No filters. Click &quot;+ Rule&quot; to add one.
        </p>
      )}
    </div>
  );
}

// ---------------------------------------------------------------------------
// Cohort Summary Stats
// ---------------------------------------------------------------------------

function CohortSummary({ filterCount }: { filterCount: number }) {
  // Simulated cohort statistics
  const estimatedSize = Math.max(50, 12547 - filterCount * 1800);

  return (
    <div className="grid grid-cols-2 gap-3 sm:grid-cols-4">
      <div className="rounded-lg bg-slate-800 p-3 text-center">
        <p className="text-xs text-gray-500">Estimated Size</p>
        <p className="text-2xl font-bold text-indigo-600">
          {estimatedSize.toLocaleString()}
        </p>
      </div>
      <div className="rounded-lg bg-slate-800 p-3 text-center">
        <p className="text-xs text-gray-500">% of Total</p>
        <p className="text-2xl font-bold text-gray-700">
          {((estimatedSize / 12547) * 100).toFixed(1)}%
        </p>
      </div>
      <div className="rounded-lg bg-slate-800 p-3 text-center">
        <p className="text-xs text-gray-500">Avg Risk Score</p>
        <p className="text-2xl font-bold text-amber-400">
          {(18 + filterCount * 3.2).toFixed(1)}%
        </p>
      </div>
      <div className="rounded-lg bg-slate-800 p-3 text-center">
        <p className="text-xs text-gray-500">Active Filters</p>
        <p className="text-2xl font-bold text-emerald-400">{filterCount}</p>
      </div>
    </div>
  );
}

// ---------------------------------------------------------------------------
// Saved Cohort List
// ---------------------------------------------------------------------------

const PRESET_COHORTS: CohortDefinition[] = [
  {
    name: "High-Risk Dense Breasts",
    description: "Patients with heterogeneously/extremely dense breasts AND lifetime risk > 20%",
    estimatedSize: 2340,
    createdAt: "2024-01-15",
    filters: {
      id: "preset-1",
      connector: "AND",
      rules: [
        { id: "p1r1", field: "breast_density", operator: "in", value: "C - Heterogeneously Dense" },
        { id: "p1r2", field: "lifetime_risk", operator: ">", value: 20 },
      ],
    },
  },
  {
    name: "BRCA Carriers Under 40",
    description: "BRCA1/2 pathogenic variant carriers under age 40",
    estimatedSize: 187,
    createdAt: "2024-02-03",
    filters: {
      id: "preset-2",
      connector: "AND",
      rules: [
        { id: "p2r1", field: "brca1_status", operator: "=", value: "Pathogenic" },
        { id: "p2r2", field: "age", operator: "<", value: 40 },
      ],
    },
  },
  {
    name: "Overdue for Screening",
    description: "Patients who haven't been screened in > 24 months",
    estimatedSize: 4521,
    createdAt: "2024-03-10",
    filters: {
      id: "preset-3",
      connector: "AND",
      rules: [
        { id: "p3r1", field: "screening_interval_months", operator: ">", value: 24 },
      ],
    },
  },
];

// ---------------------------------------------------------------------------
// Main Page
// ---------------------------------------------------------------------------

export default function CohortBuilderPage() {
  const [rootGroup, setRootGroup] = useState<FilterGroup>({
    id: "root",
    connector: "AND",
    rules: [],
  });

  const [cohortName, setCohortName] = useState("");
  const [savedMessage, setSavedMessage] = useState<string | null>(null);

  const countRules = useCallback(
    (group: FilterGroup): number => {
      let count = 0;
      for (const item of group.rules) {
        if ("connector" in item) {
          count += countRules(item);
        } else {
          count += 1;
        }
      }
      return count;
    },
    []
  );

  const filterCount = useMemo(() => countRules(rootGroup), [rootGroup, countRules]);

  const handleSave = () => {
    if (!cohortName.trim()) return;
    setSavedMessage(`Cohort "${cohortName}" saved with ${filterCount} filters.`);
    setTimeout(() => setSavedMessage(null), 3000);
  };

  const loadPreset = (preset: CohortDefinition) => {
    setRootGroup(preset.filters);
    setCohortName(preset.name);
  };

  return (
    <div className="container mx-auto px-4 py-8">
      <div className="mx-auto max-w-6xl px-4 py-8">
        <header className="mb-8">
          <h1 className="text-3xl font-bold tracking-tight">
            Cohort Discovery Builder
          </h1>
          <p className="mt-2 text-gray-500">
            Define patient cohorts with visual filters for simulation, analysis,
            and policy comparison across ScreenRoute.
          </p>
        </header>

        <div className="grid gap-6 lg:grid-cols-[1fr,320px]">
          {/* Main Builder */}
          <div className="space-y-6">
            {/* Cohort Name */}
            <div className="flex gap-3">
              <input
                type="text"
                value={cohortName}
                onChange={(e) => setCohortName(e.target.value)}
                placeholder="Cohort name..."
                className="flex-1 rounded-lg bg-white border border-gray-200 px-4 py-2 text-gray-700 placeholder-gray-400 focus:border-indigo-500 focus:outline-none"
              />
              <button
                onClick={handleSave}
                disabled={!cohortName.trim()}
                className="rounded-lg bg-indigo-600 px-6 py-2 font-medium text-white hover:bg-indigo-500 disabled:opacity-50 disabled:cursor-not-allowed transition-colors"
              >
                Save Cohort
              </button>
            </div>

            {savedMessage && (
              <div className="rounded-lg bg-emerald-50 border border-emerald-200 px-4 py-2 text-sm text-emerald-600">
                {savedMessage}
              </div>
            )}

            {/* Summary Stats */}
            <CohortSummary filterCount={filterCount} />

            {/* Filter Builder */}
            <div>
              <h2 className="text-lg font-semibold mb-3">Inclusion Criteria</h2>
              <FilterGroupEditor
                group={rootGroup}
                onUpdate={setRootGroup}
                onRemove={() => {}}
                depth={0}
              />
            </div>

            {/* Generated Query Preview */}
            {filterCount > 0 && (
              <div>
                <h3 className="text-sm font-medium text-gray-500 mb-2">
                  Query Preview
                </h3>
                <div className="rounded-lg bg-white border border-gray-200 p-3 font-mono text-xs text-gray-600 overflow-x-auto">
                  <QueryPreview group={rootGroup} />
                </div>
              </div>
            )}
          </div>

          {/* Sidebar: Saved Cohorts */}
          <div className="space-y-4">
            <h2 className="text-lg font-semibold">Saved Cohorts</h2>
            {PRESET_COHORTS.map((cohort, i) => (
              <button
                key={i}
                onClick={() => loadPreset(cohort)}
                className="w-full text-left rounded-xl border border-gray-200 bg-gray-50 p-4 hover:border-indigo-400 transition-colors"
              >
                <p className="font-medium text-gray-700">{cohort.name}</p>
                <p className="text-xs text-gray-500 mt-1">{cohort.description}</p>
                <div className="flex gap-3 mt-2 text-xs text-gray-500">
                  <span>{cohort.estimatedSize.toLocaleString()} patients</span>
                  <span>•</span>
                  <span>{cohort.createdAt}</span>
                </div>
              </button>
            ))}
          </div>
        </div>

        <AIInsightsPanel
          feature="Cohort Builder"
          prompt="Provide expert guidance on building breast cancer screening cohorts for population health analysis. Include: 1) Key cohort stratification criteria (age groups per USPSTF/ACS, risk levels by Tyrer-Cuzick/Gail, breast density categories, genetic mutation status), 2) OMOP CDM concept IDs for common screening conditions (LOINC, SNOMED, CPT codes for mammography, MRI, ultrasound), 3) Sample cohort definitions for common research questions (screening interval optimization, supplemental screening benefit, chemoprevention eligibility), 4) Statistical power calculations for screening cohort sizes, 5) Bias considerations in cohort selection (lead-time bias, length bias, overdiagnosis), 6) Data quality checks and validation rules. Include specific OMOP concept IDs and ICD-10 codes."
          title="AI Cohort Building Assistant"
        />
      </div>
    </div>
  );
}

// ---------------------------------------------------------------------------
// Query Preview (renders filter tree as readable text)
// ---------------------------------------------------------------------------

function QueryPreview({ group }: { group: FilterGroup }) {
  const renderGroup = (g: FilterGroup, depth: number): React.ReactNode => {
    const parts = g.rules.map((item, i) => {
      if ("connector" in item) {
        return (
          <span key={item.id}>
            {i > 0 && (
              <span className="text-indigo-600"> {g.connector} </span>
            )}
            (
            {renderGroup(item, depth + 1)}
            )
          </span>
        );
      }
      const field = FIELD_CATALOG.find((f) => f.name === item.field);
      return (
        <span key={item.id}>
          {i > 0 && (
            <span className="text-indigo-600"> {g.connector} </span>
          )}
          <span className="text-amber-300">{field?.label || item.field}</span>{" "}
          <span className="text-violet-400">{item.operator}</span>{" "}
          <span className="text-emerald-600">
            {JSON.stringify(item.value)}
          </span>
        </span>
      );
    });

    return <>{parts}</>;
  };

  return <>{renderGroup(group, 0)}</>;
}
