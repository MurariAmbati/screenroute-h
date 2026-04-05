// made by murari ambati
"use client";

import { useState, useRef, useCallback, useEffect } from "react";
import {
  Bot, Send, User, Loader2, Zap, ChevronRight, Sparkles,
  Shield, BarChart3, FlaskConical, Search, FileText, GitBranch,
  Dna, Activity, ArrowRight, CheckCircle2, Clock, Brain,
  Target, Scale, TrendingUp, Radiation, Stethoscope,
  Layout, ClipboardList, BookOpen, Workflow, PieChart,
  Megaphone, ChevronDown, AlertCircle, Award, Lightbulb,
  Circle, ArrowDown, HelpCircle, Star, Heart,
  FileDown, Package, Layers, Play, Code2, Terminal, Download,
} from "lucide-react";

function downloadFile(filename: string, content: string, mime = "application/json") {
  const blob = new Blob([content], { type: mime });
  const url = URL.createObjectURL(blob);
  const a = document.createElement("a");
  a.href = url;
  a.download = filename;
  document.body.appendChild(a);
  a.click();
  document.body.removeChild(a);
  URL.revokeObjectURL(url);
}

interface ToolCall {
  name: string;
  args: Record<string, unknown>;
  result: string;
}

interface Message {
  id: string;
  role: "user" | "assistant";
  content: string;
  tool_calls?: ToolCall[];
  iterations?: number;
  timestamp: Date;
}

const TOOL_META: Record<string, { icon: React.ReactNode; label: string; color: string }> = {
  compute_risk_assessment: { icon: <Shield className="h-3.5 w-3.5" />, label: "Risk Assessment", color: "text-rose-600 bg-rose-50 border-rose-200" },
  compare_screening_routes: { icon: <BarChart3 className="h-3.5 w-3.5" />, label: "Route Comparison", color: "text-blue-600 bg-blue-50 border-blue-200" },
  run_monte_carlo_simulation: { icon: <FlaskConical className="h-3.5 w-3.5" />, label: "Monte Carlo Simulation", color: "text-violet-600 bg-violet-50 border-violet-200" },
  analyze_population_equity: { icon: <Scale className="h-3.5 w-3.5" />, label: "Equity Analysis", color: "text-amber-600 bg-amber-50 border-amber-200" },
  search_clinical_evidence: { icon: <Search className="h-3.5 w-3.5" />, label: "Evidence Search", color: "text-emerald-600 bg-emerald-50 border-emerald-200" },
  generate_patient_report: { icon: <FileText className="h-3.5 w-3.5" />, label: "Report Generation", color: "text-cyan-600 bg-cyan-50 border-cyan-200" },
  counterfactual_analysis: { icon: <GitBranch className="h-3.5 w-3.5" />, label: "What-If Analysis", color: "text-orange-600 bg-orange-50 border-orange-200" },
  genetic_risk_analysis: { icon: <Dna className="h-3.5 w-3.5" />, label: "Genetic Analysis", color: "text-pink-600 bg-pink-50 border-pink-200" },
  create_interactive_feature: { icon: <Layout className="h-3.5 w-3.5" />, label: "Feature Builder", color: "text-indigo-600 bg-indigo-50 border-indigo-200" },
  deploy_survey: { icon: <ClipboardList className="h-3.5 w-3.5" />, label: "Survey Deployer", color: "text-teal-600 bg-teal-50 border-teal-200" },
  build_educational_content: { icon: <BookOpen className="h-3.5 w-3.5" />, label: "Education Builder", color: "text-sky-600 bg-sky-50 border-sky-200" },
  create_clinical_pathway: { icon: <Workflow className="h-3.5 w-3.5" />, label: "Pathway Designer", color: "text-purple-600 bg-purple-50 border-purple-200" },
  generate_data_dashboard: { icon: <PieChart className="h-3.5 w-3.5" />, label: "Dashboard Creator", color: "text-lime-600 bg-lime-50 border-lime-200" },
  create_outreach_campaign: { icon: <Megaphone className="h-3.5 w-3.5" />, label: "Campaign Designer", color: "text-fuchsia-600 bg-fuchsia-50 border-fuchsia-200" },
  compile_pdf_report: { icon: <FileDown className="h-3.5 w-3.5" />, label: "PDF Compiler", color: "text-red-600 bg-red-50 border-red-200" },
  execute_data_pipeline: { icon: <Layers className="h-3.5 w-3.5" />, label: "Data Pipeline", color: "text-slate-600 bg-slate-50 border-slate-200" },
  run_batch_analysis: { icon: <Target className="h-3.5 w-3.5" />, label: "Batch Analysis", color: "text-zinc-600 bg-zinc-50 border-zinc-200" },
  export_deployment_bundle: { icon: <Package className="h-3.5 w-3.5" />, label: "Code Export", color: "text-stone-600 bg-stone-50 border-stone-200" },
  execute_autonomous_workflow: { icon: <Play className="h-3.5 w-3.5" />, label: "Auto Workflow", color: "text-green-600 bg-green-50 border-green-200" },
};

const STARTER_PROMPTS = [
  {
    icon: <Shield className="h-5 w-5" />,
    title: "Full risk workup",
    desc: "Run a complete risk assessment, compare routes, and generate a report",
    prompt: "i'm a 47-year-old woman with bi-rads c density, one prior benign biopsy, no family history of breast cancer, first birth at age 28, white non-hispanic. run a complete risk workup: compute my risk across all models, compare screening routes for my profile, run a simulation of the best route, and generate a screening recommendation report.",
    color: "from-rose-500 to-pink-600",
  },
  {
    icon: <ClipboardList className="h-5 w-5" />,
    title: "Deploy a screening survey",
    desc: "Create a professional patient survey with scoring and interpretation",
    prompt: "create and deploy a comprehensive screening readiness survey for women aged 40-50 who haven't had a mammogram yet. include questions about knowledge of screening guidelines, perceived barriers, anxiety about the procedure, family history awareness, and decisional conflict. use validated instrument patterns. include scoring logic that categorizes patients into action-ready, needs-education, and needs-support groups.",
    color: "from-teal-500 to-cyan-600",
  },
  {
    icon: <BookOpen className="h-5 w-5" />,
    title: "Build education module",
    desc: "Create evidence-based patient education with knowledge checks",
    prompt: "build a comprehensive patient education module about breast density and supplemental screening. cover what breast density means, how it affects cancer detection, the different density categories (bi-rads a through d), what supplemental screening options exist (mri, ultrasound, contrast-enhanced mammography), and the evidence behind each option. include real statistics from the dense trial and ea1141. write at 8th grade reading level. add knowledge checks after each section.",
    color: "from-sky-500 to-blue-600",
  },
  {
    icon: <Workflow className="h-5 w-5" />,
    title: "Design clinical pathway",
    desc: "Create a decision algorithm with branching logic",
    prompt: "create a clinical pathway for managing abnormal screening mammography results. start with bi-rads assessment categories, branch into diagnostic workup based on bi-rads 0 vs 3 vs 4 vs 5, include appropriate imaging follow-up intervals, biopsy decision points, pathology result handling, and care coordination steps. cite acr and nccn guidelines at each decision node.",
    color: "from-purple-500 to-violet-600",
  },
  {
    icon: <PieChart className="h-5 w-5" />,
    title: "Generate screening dashboard",
    desc: "Create a data dashboard with metrics and charts",
    prompt: "generate a comprehensive screening program dashboard with real-world metrics. include kpis for screening rate, cancer detection rate, recall rate, ppv for biopsy, stage distribution at detection, interval cancer rate, and time-to-diagnosis. add charts showing trends over 5 years, screening rates by race/ethnicity, and age distribution of detected cancers. use data modeled on bcsc benchmarks.",
    color: "from-lime-500 to-green-600",
  },
  {
    icon: <Megaphone className="h-5 w-5" />,
    title: "Design outreach campaign",
    desc: "Create a community screening awareness campaign",
    prompt: "design a comprehensive community outreach campaign for breast cancer screening month. target three populations: black women aged 40-50 (addressing the mortality disparity gap), hispanic women in rural areas (addressing access barriers), and asian american women (addressing lower screening rates). create specific messaging, flyer content, social media posts, and sms templates for each group. include real disparity statistics and culturally appropriate messaging angles.",
    color: "from-fuchsia-500 to-pink-600",
  },
  {
    icon: <Layout className="h-5 w-5" />,
    title: "Build interactive calculator",
    desc: "Create a custom clinical calculator or decision tool",
    prompt: "create an interactive screening interval calculator. build a tool that takes a patient's age, breast density, family history, prior biopsy status, and current risk score, then recommends a personalized screening interval and modality. include a comparison showing how different guidelines would handle this patient. show the benefit-harm tradeoff for the recommended vs standard protocol.",
    color: "from-indigo-500 to-blue-600",
  },
  {
    icon: <Scale className="h-5 w-5" />,
    title: "Equity deep dive",
    desc: "Population screening disparities with evidence synthesis",
    prompt: "analyze breast cancer screening equity across racial/ethnic groups. stratify by race, ses, and rural/urban status. search for clinical evidence on disparity-reduction interventions. quantify the mortality gap and identify the top modifiable barriers to equitable screening.",
    color: "from-amber-500 to-orange-600",
  },
  {
    icon: <FileDown className="h-5 w-5" />,
    title: "Compile a full PDF report",
    desc: "Collect data from multiple sources into a structured document",
    prompt: "collect screening program data and compile a comprehensive PDF report. include sections on: current screening rates by demographic group, cancer detection metrics with benchmarks, equity gaps and disparity analysis, intervention recommendations, and a cost-effectiveness summary. pull from bcsc, seer, and nhis data sources. add an executive summary.",
    color: "from-red-500 to-rose-600",
  },
  {
    icon: <Play className="h-5 w-5" />,
    title: "Run autonomous workflow",
    desc: "Execute a multi-step task end to end autonomously",
    prompt: "run a complete autonomous workflow to set up a screening program for a rural health clinic. step 1: analyze the target population equity and access barriers. step 2: create a clinical pathway for screening intake. step 3: build a patient education module about mammography. step 4: deploy a screening readiness survey. step 5: generate a data dashboard with program kpis. step 6: compile everything into a program launch report.",
    color: "from-green-500 to-emerald-600",
  },
];

function ToolCallCard({ tool }: { tool: ToolCall }) {
  const meta = TOOL_META[tool.name] || { icon: <Zap className="h-3.5 w-3.5" />, label: tool.name, color: "text-gray-600 bg-gray-50 border-gray-200" };

  let parsedResult: Record<string, unknown> | null = null;
  try {
    parsedResult = JSON.parse(tool.result);
  } catch {
  }

  const renderType = parsedResult?._render as string | undefined;
  const deploymentCode = parsedResult?._deployment_code as string | undefined;
  const [expanded, setExpanded] = useState(!!renderType);
  const [showCode, setShowCode] = useState(false);

  return (
    <div className={`border rounded-lg overflow-hidden ${meta.color}`}>
      <button
        onClick={() => setExpanded(!expanded)}
        className="w-full flex items-center gap-2 px-3 py-2 text-left text-xs font-medium hover:opacity-80 transition-opacity"
      >
        {meta.icon}
        <span>{meta.label}</span>
        {renderType && <span className="ml-1 px-1.5 py-0.5 rounded text-[9px] bg-white/60 font-semibold uppercase">live preview</span>}
        {deploymentCode && <span className="ml-1 px-1.5 py-0.5 rounded text-[9px] bg-gray-800 text-white font-semibold uppercase">code</span>}
        <CheckCircle2 className="h-3 w-3 ml-auto opacity-60" />
        <ChevronRight className={`h-3 w-3 transition-transform ${expanded ? "rotate-90" : ""}`} />
      </button>
      {expanded && parsedResult && (
        <div className="flex items-center gap-1 px-3 py-1 bg-gray-50 border-t border-b text-[10px]">
          <button
            onClick={(e) => { e.stopPropagation(); downloadFile(`${tool.name}_result.json`, JSON.stringify(parsedResult, null, 2)); }}
            className="flex items-center gap-1 px-2 py-0.5 rounded hover:bg-gray-200 text-gray-500 hover:text-gray-700 transition-colors"
          >
            <Download className="h-3 w-3" /> json
          </button>
          {deploymentCode && (
            <button
              onClick={(e) => { e.stopPropagation(); downloadFile(`${tool.name}.tsx`, deploymentCode, "text/typescript"); }}
              className="flex items-center gap-1 px-2 py-0.5 rounded hover:bg-gray-200 text-gray-500 hover:text-gray-700 transition-colors"
            >
              <Download className="h-3 w-3" /> .tsx
            </button>
          )}
          {renderType === "report" && (
            <button
              onClick={(e) => {
                e.stopPropagation();
                const sections = (parsedResult.sections as Array<Record<string, unknown>>) || [];
                const md = [`# ${parsedResult.title}\n`, parsedResult.executive_summary ? `## Executive Summary\n${parsedResult.executive_summary}\n` : "", ...sections.map((s) => `## ${s.heading}\n${s.content}\n`)].join("\n");
                downloadFile(`${(parsedResult.title as string || "report").replace(/[^a-z0-9]+/gi, "_")}.md`, md, "text/markdown");
              }}
              className="flex items-center gap-1 px-2 py-0.5 rounded hover:bg-gray-200 text-gray-500 hover:text-gray-700 transition-colors"
            >
              <Download className="h-3 w-3" /> report .md
            </button>
          )}
          {renderType === "dashboard" && (
            <button
              onClick={(e) => {
                e.stopPropagation();
                const metrics = (parsedResult.metrics as Array<Record<string, unknown>>) || [];
                const csv = ["label,value,change,trend", ...metrics.map((m) => `"${m.label}","${m.value}","${m.change}","${m.trend}"`)].join("\n");
                downloadFile(`dashboard_metrics.csv`, csv, "text/csv");
              }}
              className="flex items-center gap-1 px-2 py-0.5 rounded hover:bg-gray-200 text-gray-500 hover:text-gray-700 transition-colors"
            >
              <Download className="h-3 w-3" /> metrics .csv
            </button>
          )}
          {renderType === "batch" && (
            <button
              onClick={(e) => {
                e.stopPropagation();
                const cohorts = (parsedResult.cohorts as Array<Record<string, unknown>>) || [];
                const csv = ["cohort,size,screening_rate,detection_rate,fp_rate,late_stage", ...cohorts.map((c) => { const r = c.results as Record<string,number>; return `"${c.name}",${c.size},${r.screening_rate},${r.detection_rate_per_1000},${r.false_positive_rate},${r.late_stage_pct}`; })].join("\n");
                downloadFile(`batch_analysis.csv`, csv, "text/csv");
              }}
              className="flex items-center gap-1 px-2 py-0.5 rounded hover:bg-gray-200 text-gray-500 hover:text-gray-700 transition-colors"
            >
              <Download className="h-3 w-3" /> results .csv
            </button>
          )}
          {renderType === "survey" && (
            <button
              onClick={(e) => {
                e.stopPropagation();
                const qs = (parsedResult.questions as Array<Record<string,unknown>>) || [];
                const csv = ["id,question,type,required", ...qs.map((q) => `"${q.id}","${(q.text as string || "").replace(/"/g, "'")}","${q.type}",${q.required}`)].join("\n");
                downloadFile(`survey_questions.csv`, csv, "text/csv");
              }}
              className="flex items-center gap-1 px-2 py-0.5 rounded hover:bg-gray-200 text-gray-500 hover:text-gray-700 transition-colors"
            >
              <Download className="h-3 w-3" /> questions .csv
            </button>
          )}
        </div>
      )}
      {expanded && parsedResult && (
        <div className="bg-white/80">
          {deploymentCode && (
            <div className="flex border-b bg-gray-50">
              <button
                onClick={() => setShowCode(false)}
                className={`px-3 py-1.5 text-[10px] font-semibold transition-colors ${
                  !showCode ? "bg-white border-b-2 border-violet-500 text-violet-700" : "text-gray-400 hover:text-gray-600"
                }`}
              >
                preview
              </button>
              <button
                onClick={() => setShowCode(true)}
                className={`px-3 py-1.5 text-[10px] font-semibold flex items-center gap-1 transition-colors ${
                  showCode ? "bg-white border-b-2 border-violet-500 text-violet-700" : "text-gray-400 hover:text-gray-600"
                }`}
              >
                <Code2 className="h-3 w-3" /> deployment code
              </button>
            </div>
          )}
          {showCode && deploymentCode ? (
            <div className="px-3 pb-3 pt-2 max-h-80 overflow-auto">
              <pre className="text-[11px] font-mono text-gray-700 whitespace-pre-wrap bg-gray-900 text-gray-100 rounded p-3 leading-relaxed">{deploymentCode}</pre>
            </div>
          ) : renderType ? (
            <RenderCreation type={renderType} data={parsedResult} />
          ) : (
            <div className="px-3 pb-3 text-xs font-mono opacity-80 max-h-60 overflow-auto">
              <pre className="whitespace-pre-wrap break-words">{JSON.stringify(parsedResult, null, 2)}</pre>
            </div>
          )}
        </div>
      )}
    </div>
  );
}

function RenderCreation({ type, data }: { type: string; data: Record<string, unknown> }) {
  switch (type) {
    case "survey":
      return <SurveyPreview data={data} />;
    case "education":
      return <EducationPreview data={data} />;
    case "feature":
      return <FeaturePreview data={data} />;
    case "pathway":
      return <PathwayPreview data={data} />;
    case "dashboard":
      return <DashboardPreview data={data} />;
    case "campaign":
      return <CampaignPreview data={data} />;
    case "report":
      return <ReportPreview data={data} />;
    case "pipeline":
      return <PipelinePreview data={data} />;
    case "batch":
      return <BatchPreview data={data} />;
    case "bundle":
      return <BundlePreview data={data} />;
    case "workflow":
      return <WorkflowPreview data={data} />;
    default:
      return (
        <div className="px-3 pb-3 text-xs font-mono opacity-80 max-h-60 overflow-auto">
          <pre className="whitespace-pre-wrap break-words">{JSON.stringify(data, null, 2)}</pre>
        </div>
      );
  }
}

function SurveyPreview({ data }: { data: Record<string, unknown> }) {
  const [answers, setAnswers] = useState<Record<string, string | number>>({});
  const [submitted, setSubmitted] = useState(false);

  const questions = (data.questions as Array<Record<string, unknown>>) || [];
  const scoring = data.scoring as Record<string, unknown> | undefined;
  const interpretation = (scoring?.interpretation as Array<Record<string, unknown>>) || [];

  const totalScore = Object.values(answers).reduce((sum: number, v) => sum + (typeof v === "number" ? v : 0), 0);

  const getInterpretation = () => {
    for (const interp of interpretation) {
      const range = (interp.range as string) || "";
      const [low, high] = range.split("-").map(Number);
      if (!isNaN(low) && !isNaN(high) && totalScore >= low && totalScore <= high) {
        return interp;
      }
    }
    return null;
  };

  const LIKERT_5 = ["strongly disagree", "disagree", "neutral", "agree", "strongly agree"];
  const LIKERT_7 = ["strongly disagree", "disagree", "somewhat disagree", "neutral", "somewhat agree", "agree", "strongly agree"];

  return (
    <div className="p-4 space-y-4 max-h-[500px] overflow-y-auto">
      <div className="flex items-center justify-between">
        <div>
          <h3 className="text-sm font-bold text-gray-900">{data.title as string}</h3>
          <p className="text-xs text-gray-500 mt-0.5">{data.description as string}</p>
        </div>
        <div className="flex items-center gap-2">
          {!!data.validated_instrument && (
            <span className="text-[9px] px-2 py-0.5 rounded-full bg-emerald-100 text-emerald-700 font-semibold">validated</span>
          )}
          <span className="text-[9px] px-2 py-0.5 rounded-full bg-teal-100 text-teal-700 font-semibold">
            ~{data.estimated_time_minutes as number} min
          </span>
        </div>
      </div>

      {!submitted ? (
        <>
          {questions.map((q, i) => (
            <div key={q.id as string} className="border rounded-lg p-3 bg-gray-50/50">
              <div className="flex items-start gap-2 mb-2">
                <span className="text-[10px] font-bold text-gray-400 mt-0.5">{i + 1}.</span>
                <span className="text-xs text-gray-800 font-medium">{q.text as string}</span>
                {!!q.required && <span className="text-rose-400 text-xs">*</span>}
              </div>

              {(q.type === "likert_5" || q.type === "likert_7") && (
                <div className="flex gap-1 ml-4">
                  {(q.type === "likert_5" ? LIKERT_5 : LIKERT_7).map((label, li) => (
                    <button
                      key={li}
                      onClick={() => setAnswers((p) => ({ ...p, [q.id as string]: li + 1 }))}
                      className={`flex-1 text-[9px] py-1.5 px-1 rounded border transition-all ${
                        answers[q.id as string] === li + 1
                          ? "bg-teal-600 text-white border-teal-600"
                          : "bg-white text-gray-600 border-gray-200 hover:border-teal-300"
                      }`}
                    >
                      {label}
                    </button>
                  ))}
                </div>
              )}

              {q.type === "yes_no" && (
                <div className="flex gap-2 ml-4">
                  {["yes", "no"].map((opt) => (
                    <button
                      key={opt}
                      onClick={() => setAnswers((p) => ({ ...p, [q.id as string]: opt === "yes" ? 1 : 0 }))}
                      className={`px-4 py-1.5 rounded border text-xs transition-all ${
                        answers[q.id as string] === (opt === "yes" ? 1 : 0)
                          ? "bg-teal-600 text-white border-teal-600"
                          : "bg-white text-gray-600 border-gray-200 hover:border-teal-300"
                      }`}
                    >
                      {opt}
                    </button>
                  ))}
                </div>
              )}

              {q.type === "multiple_choice" && (
                <div className="space-y-1 ml-4">
                  {((q.options as string[]) || []).map((opt, oi) => (
                    <button
                      key={oi}
                      onClick={() => setAnswers((p) => ({ ...p, [q.id as string]: oi }))}
                      className={`w-full text-left px-3 py-1.5 rounded border text-xs transition-all ${
                        answers[q.id as string] === oi
                          ? "bg-teal-600 text-white border-teal-600"
                          : "bg-white text-gray-600 border-gray-200 hover:border-teal-300"
                      }`}
                    >
                      {opt}
                    </button>
                  ))}
                </div>
              )}

              {q.type === "numeric_scale" && (
                <div className="flex gap-1 ml-4">
                  {Array.from({ length: 10 }, (_, i) => i + 1).map((n) => (
                    <button
                      key={n}
                      onClick={() => setAnswers((p) => ({ ...p, [q.id as string]: n }))}
                      className={`w-8 h-8 rounded-full text-xs font-medium transition-all ${
                        answers[q.id as string] === n
                          ? "bg-teal-600 text-white"
                          : "bg-white text-gray-600 border border-gray-200 hover:border-teal-300"
                      }`}
                    >
                      {n}
                    </button>
                  ))}
                </div>
              )}

              {q.type === "free_text" && (
                <textarea
                  className="w-full ml-4 text-xs border rounded p-2 mt-1 focus:outline-none focus:ring-1 focus:ring-teal-500"
                  rows={2}
                  placeholder="your response..."
                  onChange={(e) => setAnswers((p) => ({ ...p, [q.id as string]: e.target.value }))}
                />
              )}
            </div>
          ))}

          <button
            onClick={() => setSubmitted(true)}
            disabled={Object.keys(answers).length < questions.filter((q) => q.required).length}
            className="w-full py-2 rounded-lg bg-teal-600 text-white text-xs font-semibold hover:bg-teal-700 disabled:opacity-40 transition-colors"
          >
            submit survey ({Object.keys(answers).length}/{questions.length} answered)
          </button>
        </>
      ) : (
        <div className="border rounded-lg p-4 bg-gradient-to-br from-teal-50 to-cyan-50">
          <div className="flex items-center gap-2 mb-3">
            <CheckCircle2 className="h-5 w-5 text-teal-600" />
            <span className="text-sm font-bold text-teal-800">survey complete</span>
          </div>
          <div className="text-2xl font-bold text-teal-700 mb-1">score: {totalScore}</div>
          {getInterpretation() && (
            <div className="mt-2 p-2 rounded bg-white/60">
              <div className="text-xs font-semibold text-gray-800">{(getInterpretation() as Record<string, unknown>).label as string}</div>
              <div className="text-xs text-gray-600 mt-0.5">{(getInterpretation() as Record<string, unknown>).description as string}</div>
            </div>
          )}
        </div>
      )}
    </div>
  );
}

function EducationPreview({ data }: { data: Record<string, unknown> }) {
  const [activeModule, setActiveModule] = useState(0);
  const [showAnswer, setShowAnswer] = useState(false);
  const modules = (data.modules as Array<Record<string, unknown>>) || [];

  return (
    <div className="p-4 space-y-3 max-h-[500px] overflow-y-auto">
      <div className="flex items-center justify-between">
        <div>
          <h3 className="text-sm font-bold text-gray-900">{data.title as string}</h3>
          <div className="flex items-center gap-2 mt-0.5">
            <span className="text-[9px] px-2 py-0.5 rounded-full bg-sky-100 text-sky-700 font-semibold">{data.audience as string}</span>
            <span className="text-[9px] px-2 py-0.5 rounded-full bg-blue-100 text-blue-700 font-semibold">{data.reading_level as string}</span>
          </div>
        </div>
        <BookOpen className="h-5 w-5 text-sky-500" />
      </div>

      <div className="flex gap-1 overflow-x-auto">
        {modules.map((m, i) => (
          <button
            key={i}
            onClick={() => { setActiveModule(i); setShowAnswer(false); }}
            className={`px-3 py-1.5 rounded-lg text-[10px] font-medium whitespace-nowrap transition-all ${
              i === activeModule ? "bg-sky-600 text-white" : "bg-gray-100 text-gray-600 hover:bg-sky-50"
            }`}
          >
            {i + 1}. {(m.title as string)?.slice(0, 25)}
          </button>
        ))}
      </div>

      {!!modules[activeModule] && (
        <div className="space-y-3">
          <h4 className="text-xs font-bold text-gray-800">{modules[activeModule].title as string}</h4>

          {((modules[activeModule].key_points as string[]) || []).length > 0 && (
            <div className="space-y-1">
              <div className="text-[10px] font-semibold text-sky-600 uppercase tracking-wider flex items-center gap-1">
                <Lightbulb className="h-3 w-3" /> key points
              </div>
              {((modules[activeModule].key_points as string[]) || []).map((p: string, i: number) => (
                <div key={i} className="flex items-start gap-2 text-xs text-gray-700">
                  <CheckCircle2 className="h-3 w-3 text-sky-500 mt-0.5 flex-shrink-0" />
                  <span>{p}</span>
                </div>
              ))}
            </div>
          )}

          {((modules[activeModule].statistics as string[]) || []).length > 0 && (
            <div className="space-y-1">
              <div className="text-[10px] font-semibold text-blue-600 uppercase tracking-wider flex items-center gap-1">
                <BarChart3 className="h-3 w-3" /> statistics
              </div>
              {((modules[activeModule].statistics as string[]) || []).map((s: string, i: number) => (
                <div key={i} className="flex items-start gap-2 text-xs text-gray-700 bg-blue-50/50 px-2 py-1 rounded">
                  <TrendingUp className="h-3 w-3 text-blue-500 mt-0.5 flex-shrink-0" />
                  <span>{s}</span>
                </div>
              ))}
            </div>
          )}

          {((modules[activeModule].clinical_pearls as string[]) || []).length > 0 && (
            <div className="space-y-1">
              <div className="text-[10px] font-semibold text-amber-600 uppercase tracking-wider flex items-center gap-1">
                <Award className="h-3 w-3" /> clinical pearls
              </div>
              {((modules[activeModule].clinical_pearls as string[]) || []).map((p: string, i: number) => (
                <div key={i} className="flex items-start gap-2 text-xs text-amber-800 bg-amber-50/50 px-2 py-1.5 rounded border border-amber-100">
                  <Star className="h-3 w-3 text-amber-500 mt-0.5 flex-shrink-0" />
                  <span>{p}</span>
                </div>
              ))}
            </div>
          )}

          {((modules[activeModule].common_myths as string[]) || []).length > 0 && (
            <div className="space-y-1">
              <div className="text-[10px] font-semibold text-rose-600 uppercase tracking-wider flex items-center gap-1">
                <AlertCircle className="h-3 w-3" /> myths vs facts
              </div>
              {((modules[activeModule].common_myths as string[]) || []).map((m: string, i: number) => (
                <div key={i} className="flex items-start gap-2 text-xs text-rose-700 bg-rose-50/50 px-2 py-1 rounded">
                  <AlertCircle className="h-3 w-3 text-rose-400 mt-0.5 flex-shrink-0" />
                  <span>{m}</span>
                </div>
              ))}
            </div>
          )}

          {!!modules[activeModule].knowledge_check && (
            <div className="border-2 border-dashed border-sky-200 rounded-lg p-3 bg-sky-50/30">
              <div className="text-[10px] font-semibold text-sky-600 uppercase tracking-wider flex items-center gap-1 mb-2">
                <HelpCircle className="h-3 w-3" /> knowledge check
              </div>
              <div className="text-xs text-gray-800 font-medium mb-2">
                {((modules[activeModule].knowledge_check as Record<string, string>).question)}
              </div>
              <button
                onClick={() => setShowAnswer(!showAnswer)}
                className="text-[10px] px-3 py-1 rounded bg-sky-600 text-white hover:bg-sky-700 transition-colors"
              >
                {showAnswer ? "hide answer" : "reveal answer"}
              </button>
              {showAnswer && (
                <div className="mt-2 space-y-1">
                  <div className="text-xs text-sky-800 font-semibold">
                    {(modules[activeModule].knowledge_check as Record<string, string>).correct_answer}
                  </div>
                  <div className="text-xs text-gray-600">
                    {(modules[activeModule].knowledge_check as Record<string, string>).explanation}
                  </div>
                </div>
              )}
            </div>
          )}
        </div>
      )}

      {((data.citations as string[]) || []).length > 0 && (
        <div className="border-t pt-2">
          <div className="text-[9px] text-gray-400 font-semibold uppercase tracking-wider mb-1">references</div>
          {((data.citations as string[]) || []).map((c: string, i: number) => (
            <div key={i} className="text-[9px] text-gray-500">{i + 1}. {c}</div>
          ))}
        </div>
      )}
    </div>
  );
}

function FeaturePreview({ data }: { data: Record<string, unknown> }) {
  const sections = (data.sections as Array<Record<string, unknown>>) || [];
  const colorScheme = (data.color_scheme as string) || "violet";
  const colorMap: Record<string, string> = {
    rose: "from-rose-500 to-rose-600 bg-rose-50 border-rose-200 text-rose-700",
    violet: "from-violet-500 to-violet-600 bg-violet-50 border-violet-200 text-violet-700",
    blue: "from-blue-500 to-blue-600 bg-blue-50 border-blue-200 text-blue-700",
    emerald: "from-emerald-500 to-emerald-600 bg-emerald-50 border-emerald-200 text-emerald-700",
    amber: "from-amber-500 to-amber-600 bg-amber-50 border-amber-200 text-amber-700",
    cyan: "from-cyan-500 to-cyan-600 bg-cyan-50 border-cyan-200 text-cyan-700",
    indigo: "from-indigo-500 to-indigo-600 bg-indigo-50 border-indigo-200 text-indigo-700",
  };
  const colors = colorMap[colorScheme] || colorMap.violet;

  return (
    <div className="p-4 space-y-3 max-h-[500px] overflow-y-auto">
      <div className="flex items-center gap-3">
        <div className={`h-8 w-8 rounded-lg bg-gradient-to-br ${colors.split(" ").slice(0, 2).join(" ")} flex items-center justify-center`}>
          <Layout className="h-4 w-4 text-white" />
        </div>
        <div>
          <h3 className="text-sm font-bold text-gray-900">{data.title as string}</h3>
          {!!data.description && <p className="text-[10px] text-gray-500">{data.description as string}</p>}
        </div>
        <span className="ml-auto text-[9px] px-2 py-0.5 rounded-full bg-indigo-100 text-indigo-700 font-semibold">
          {data.feature_type as string}
        </span>
      </div>

      {sections.map((section, i) => (
        <div key={i} className="border rounded-lg p-3">
          {!!section.heading && <div className="text-xs font-semibold text-gray-800 mb-1">{section.heading as string}</div>}

          {section.type === "stat_grid" && (
            <div className="grid grid-cols-2 gap-2">
              {(section.content as string).split(";").map((stat, si) => {
                const [label, value] = stat.split(":").map((s) => s.trim());
                return (
                  <div key={si} className="bg-gray-50 rounded p-2 text-center">
                    <div className="text-lg font-bold text-gray-800">{value}</div>
                    <div className="text-[9px] text-gray-500">{label}</div>
                  </div>
                );
              })}
            </div>
          )}

          {section.type === "checklist" && (
            <div className="space-y-1">
              {(section.content as string).split(";").map((item, ci) => (
                <div key={ci} className="flex items-center gap-2 text-xs text-gray-700">
                  <CheckCircle2 className="h-3 w-3 text-emerald-500" />
                  <span>{item.trim()}</span>
                </div>
              ))}
            </div>
          )}

          {section.type === "callout" && (
            <div className={`${colors.split(" ").slice(2, 4).join(" ")} border rounded-lg p-3`}>
              <div className="text-xs">{section.content as string}</div>
            </div>
          )}

          {(section.type === "text" || !section.type) && (
            <div className="text-xs text-gray-700 leading-relaxed">{section.content as string}</div>
          )}

          {section.type === "timeline" && (
            <div className="space-y-2 pl-4 border-l-2 border-gray-200">
              {(section.content as string).split(";").map((step, si) => (
                <div key={si} className="relative">
                  <div className="absolute -left-[21px] top-1 h-2.5 w-2.5 rounded-full bg-violet-500 border-2 border-white" />
                  <div className="text-xs text-gray-700 ml-2">{step.trim()}</div>
                </div>
              ))}
            </div>
          )}

          {section.type === "comparison" && (
            <div className="grid grid-cols-2 gap-2">
              {(section.content as string).split(";").map((item, ci) => {
                const [a, b] = item.split("vs").map((s) => s.trim());
                return (
                  <div key={ci} className="flex items-center gap-1 text-[10px]">
                    <span className="font-medium text-emerald-700">{a}</span>
                    <span className="text-gray-400">vs</span>
                    <span className="font-medium text-rose-700">{b}</span>
                  </div>
                );
              })}
            </div>
          )}
        </div>
      ))}
    </div>
  );
}

function PathwayPreview({ data }: { data: Record<string, unknown> }) {
  const steps = (data.steps as Array<Record<string, unknown>>) || [];

  const stepColors: Record<string, string> = {
    start: "bg-emerald-100 border-emerald-300 text-emerald-800",
    decision: "bg-amber-100 border-amber-300 text-amber-800",
    action: "bg-blue-100 border-blue-300 text-blue-800",
    assessment: "bg-violet-100 border-violet-300 text-violet-800",
    referral: "bg-pink-100 border-pink-300 text-pink-800",
    endpoint: "bg-gray-100 border-gray-300 text-gray-800",
    wait: "bg-sky-100 border-sky-300 text-sky-800",
  };

  const stepIcons: Record<string, React.ReactNode> = {
    start: <Circle className="h-3 w-3" />,
    decision: <HelpCircle className="h-3 w-3" />,
    action: <CheckCircle2 className="h-3 w-3" />,
    assessment: <Search className="h-3 w-3" />,
    referral: <ArrowRight className="h-3 w-3" />,
    endpoint: <Target className="h-3 w-3" />,
    wait: <Clock className="h-3 w-3" />,
  };

  return (
    <div className="p-4 space-y-3 max-h-[500px] overflow-y-auto">
      <div className="flex items-center justify-between">
        <div>
          <h3 className="text-sm font-bold text-gray-900">{data.title as string}</h3>
          <span className="text-[9px] px-2 py-0.5 rounded-full bg-purple-100 text-purple-700 font-semibold">
            {data.pathway_type as string}
          </span>
        </div>
        <Workflow className="h-5 w-5 text-purple-500" />
      </div>

      {!!data.entry_criteria && (
        <div className="text-xs text-gray-600 bg-gray-50 rounded p-2 border">
          <span className="font-semibold">entry criteria: </span>{data.entry_criteria as string}
        </div>
      )}

      <div className="space-y-1">
        {steps.map((step, i) => {
          const stepType = (step.type as string) || "action";
          const branches = (step.branches as Array<Record<string, string>>) || [];
          return (
            <div key={i} className="relative">
              {i > 0 && (
                <div className="flex justify-center py-0.5">
                  <ArrowDown className="h-3 w-3 text-gray-300" />
                </div>
              )}
              <div className={`border rounded-lg p-3 ${stepColors[stepType] || stepColors.action}`}>
                <div className="flex items-center gap-2 mb-1">
                  {stepIcons[stepType] || stepIcons.action}
                  <span className="text-xs font-semibold">{step.label as string}</span>
                  {!!step.time_frame && (
                    <span className="ml-auto text-[9px] opacity-60 flex items-center gap-0.5">
                      <Clock className="h-2.5 w-2.5" /> {step.time_frame as string}
                    </span>
                  )}
                </div>
                {!!step.description && <div className="text-[10px] opacity-80 ml-5">{step.description as string}</div>}
                {!!step.evidence && <div className="text-[9px] opacity-50 ml-5 mt-0.5 italic">source: {step.evidence as string}</div>}

                {branches.length > 0 && (
                  <div className="mt-2 ml-5 space-y-1">
                    {branches.map((b, bi) => (
                      <div key={bi} className="flex items-center gap-1 text-[10px]">
                        <ChevronRight className="h-2.5 w-2.5 opacity-50" />
                        <span className="font-medium">{b.condition}</span>
                        <ArrowRight className="h-2.5 w-2.5 opacity-30" />
                        <span className="opacity-70">{b.next_step}</span>
                      </div>
                    ))}
                  </div>
                )}
              </div>
            </div>
          );
        })}
      </div>

      {!!data.guideline_source && (
        <div className="text-[9px] text-gray-400 border-t pt-2">
          guideline source: {data.guideline_source as string}
        </div>
      )}
    </div>
  );
}

function DashboardPreview({ data }: { data: Record<string, unknown> }) {
  const metrics = (data.metrics as Array<Record<string, unknown>>) || [];
  const charts = (data.charts as Array<Record<string, unknown>>) || [];

  const metricColors: Record<string, string> = {
    green: "bg-emerald-50 border-emerald-200 text-emerald-700",
    red: "bg-rose-50 border-rose-200 text-rose-700",
    amber: "bg-amber-50 border-amber-200 text-amber-700",
    blue: "bg-blue-50 border-blue-200 text-blue-700",
  };

  const trendIcons: Record<string, React.ReactNode> = {
    up: <TrendingUp className="h-3 w-3 text-emerald-500" />,
    down: <TrendingUp className="h-3 w-3 text-rose-500 rotate-180" />,
    stable: <ArrowRight className="h-3 w-3 text-gray-400" />,
  };

  return (
    <div className="p-4 space-y-3 max-h-[500px] overflow-y-auto">
      <div className="flex items-center justify-between">
        <div>
          <h3 className="text-sm font-bold text-gray-900">{data.title as string}</h3>
          <div className="flex items-center gap-2 mt-0.5">
            <span className="text-[9px] px-2 py-0.5 rounded-full bg-lime-100 text-lime-700 font-semibold">{data.dashboard_type as string}</span>
            {!!data.time_period && <span className="text-[9px] text-gray-400">{data.time_period as string}</span>}
          </div>
        </div>
        <PieChart className="h-5 w-5 text-lime-500" />
      </div>

      <div className="grid grid-cols-2 lg:grid-cols-3 gap-2">
        {metrics.map((m, i) => {
          const color = metricColors[(m.color as string) || "blue"] || metricColors.blue;
          return (
            <div key={i} className={`border rounded-lg p-2.5 ${color}`}>
              <div className="text-[9px] font-medium opacity-70">{m.label as string}</div>
              <div className="text-lg font-bold mt-0.5">{m.value as string}</div>
              <div className="flex items-center gap-1 mt-0.5">
                {trendIcons[(m.trend as string) || "stable"]}
                <span className="text-[9px]">{m.change as string}</span>
                {!!m.target && <span className="text-[9px] opacity-50 ml-auto">target: {m.target as string}</span>}
              </div>
            </div>
          );
        })}
      </div>

      {charts.map((chart, i) => {
        const chartData = (chart.data as Array<Record<string, unknown>>) || [];
        const maxVal = Math.max(...chartData.map((d) => (d.value as number) || 0), 1);

        return (
          <div key={i} className="border rounded-lg p-3">
            <div className="text-xs font-semibold text-gray-800 mb-2">{chart.title as string}</div>

            {(chart.type === "bar" || !chart.type) && (
              <div className="space-y-1.5">
                {chartData.map((d, di) => (
                  <div key={di} className="flex items-center gap-2">
                    <span className="text-[9px] text-gray-500 w-20 truncate text-right">{d.label as string}</span>
                    <div className="flex-1 h-5 bg-gray-100 rounded-full overflow-hidden">
                      <div
                        className="h-full bg-gradient-to-r from-lime-400 to-emerald-500 rounded-full transition-all duration-500 flex items-center justify-end pr-1"
                        style={{ width: `${((d.value as number) / maxVal) * 100}%` }}
                      >
                        <span className="text-[8px] text-white font-bold">{d.value as number}</span>
                      </div>
                    </div>
                  </div>
                ))}
              </div>
            )}

            {chart.type === "pie" && (
              <div className="flex flex-wrap gap-2">
                {chartData.map((d, di) => {
                  const pct = ((d.value as number) / chartData.reduce((s, x) => s + ((x.value as number) || 0), 0) * 100).toFixed(1);
                  const pieColors = ["bg-emerald-500", "bg-blue-500", "bg-amber-500", "bg-rose-500", "bg-violet-500", "bg-cyan-500"];
                  return (
                    <div key={di} className="flex items-center gap-1.5">
                      <div className={`h-2.5 w-2.5 rounded-full ${pieColors[di % pieColors.length]}`} />
                      <span className="text-[9px] text-gray-600">{d.label as string} ({pct}%)</span>
                    </div>
                  );
                })}
              </div>
            )}
          </div>
        );
      })}

      {!!data.data_source && (
        <div className="text-[9px] text-gray-400 border-t pt-2">data source: {data.data_source as string}</div>
      )}
    </div>
  );
}

function CampaignPreview({ data }: { data: Record<string, unknown> }) {
  const [activeTab, setActiveTab] = useState<"overview" | "materials" | "populations">("overview");
  const populations = (data.target_populations as Array<Record<string, unknown>>) || [];
  const materials = (data.materials as Array<Record<string, unknown>>) || [];
  const keyMessages = (data.key_messages as string[]) || [];
  const metricsToTrack = (data.metrics_to_track as string[]) || [];

  return (
    <div className="p-4 space-y-3 max-h-[500px] overflow-y-auto">
      <div className="flex items-center justify-between">
        <div>
          <h3 className="text-sm font-bold text-gray-900">{data.campaign_name as string}</h3>
          <p className="text-[10px] text-gray-500 mt-0.5">{data.objective as string}</p>
        </div>
        <Megaphone className="h-5 w-5 text-fuchsia-500" />
      </div>

      <div className="flex gap-1">
        {(["overview", "populations", "materials"] as const).map((tab) => (
          <button
            key={tab}
            onClick={() => setActiveTab(tab)}
            className={`px-3 py-1 rounded-lg text-[10px] font-medium transition-all ${
              tab === activeTab ? "bg-fuchsia-600 text-white" : "bg-gray-100 text-gray-600 hover:bg-fuchsia-50"
            }`}
          >
            {tab}
          </button>
        ))}
      </div>

      {activeTab === "overview" && (
        <div className="space-y-3">
          <div>
            <div className="text-[10px] font-semibold text-fuchsia-600 uppercase tracking-wider mb-1">key messages</div>
            {keyMessages.map((m, i) => (
              <div key={i} className="flex items-start gap-2 text-xs text-gray-700 mb-1">
                <Heart className="h-3 w-3 text-fuchsia-400 mt-0.5 flex-shrink-0" />
                <span>{m}</span>
              </div>
            ))}
          </div>
          {metricsToTrack.length > 0 && (
            <div>
              <div className="text-[10px] font-semibold text-gray-600 uppercase tracking-wider mb-1">metrics to track</div>
              <div className="flex flex-wrap gap-1">
                {metricsToTrack.map((m, i) => (
                  <span key={i} className="text-[9px] px-2 py-0.5 rounded-full bg-gray-100 text-gray-600">{m}</span>
                ))}
              </div>
            </div>
          )}
          <div className="text-[9px] px-2 py-1 rounded bg-fuchsia-50 text-fuchsia-700 border border-fuchsia-200">
            budget tier: {data.budget_tier as string}
          </div>
        </div>
      )}

      {activeTab === "populations" && (
        <div className="space-y-2">
          {populations.map((pop, i) => (
            <div key={i} className="border rounded-lg p-3">
              <div className="text-xs font-semibold text-gray-800 mb-1">{pop.segment as string}</div>
              <div className="text-[10px] text-gray-600 mb-2 italic">&ldquo;{pop.messaging_angle as string}&rdquo;</div>
              <div className="flex flex-wrap gap-1 mb-1">
                {((pop.barriers as string[]) || []).map((b, bi) => (
                  <span key={bi} className="text-[9px] px-1.5 py-0.5 rounded bg-rose-50 text-rose-600 border border-rose-200">{b}</span>
                ))}
              </div>
              <div className="flex flex-wrap gap-1">
                {((pop.preferred_channels as string[]) || []).map((c, ci) => (
                  <span key={ci} className="text-[9px] px-1.5 py-0.5 rounded bg-blue-50 text-blue-600 border border-blue-200">{c}</span>
                ))}
              </div>
            </div>
          ))}
        </div>
      )}

      {activeTab === "materials" && (
        <div className="space-y-2">
          {materials.length === 0 ? (
            <div className="text-xs text-gray-400 text-center py-4">no materials generated yet</div>
          ) : (
            materials.map((mat, i) => (
              <div key={i} className="border rounded-lg p-3">
                <div className="flex items-center gap-2 mb-1">
                  <span className="text-[9px] px-1.5 py-0.5 rounded bg-fuchsia-100 text-fuchsia-700 font-semibold">{mat.type as string}</span>
                  <span className="text-xs font-semibold text-gray-800">{mat.title as string}</span>
                  {!!mat.language && mat.language !== "english" && (
                    <span className="text-[9px] px-1.5 py-0.5 rounded bg-gray-100 text-gray-600">{mat.language as string}</span>
                  )}
                </div>
                <div className="text-xs text-gray-600 whitespace-pre-wrap bg-gray-50 rounded p-2 mt-1">{mat.content as string}</div>
              </div>
            ))
          )}
        </div>
      )}
    </div>
  );
}

function ReportPreview({ data }: { data: Record<string, unknown> }) {
  const sections = (data.sections as Array<Record<string, unknown>>) || [];
  const dataSources = (data.data_sources as string[]) || [];

  return (
    <div className="p-4 space-y-3 max-h-[500px] overflow-y-auto">
      <div className="flex items-center justify-between">
        <div>
          <h3 className="text-sm font-bold text-gray-900">{data.title as string}</h3>
          <div className="flex items-center gap-2 mt-0.5">
            <span className="text-[9px] px-2 py-0.5 rounded-full bg-red-100 text-red-700 font-semibold">{data.report_type as string}</span>
            <span className="text-[9px] text-gray-400">{data.page_count as number} pages / {data.word_count as number} words</span>
          </div>
        </div>
        <div className="flex gap-1">
          {((data.export_formats as string[]) || []).map((f) => (
            <span key={f} className="text-[9px] px-1.5 py-0.5 rounded bg-gray-100 text-gray-600 font-semibold uppercase">{f}</span>
          ))}
        </div>
      </div>

      {!!data.executive_summary && (
        <div className="bg-red-50 border border-red-200 rounded-lg p-3">
          <div className="text-[10px] font-semibold text-red-600 uppercase tracking-wider mb-1 flex items-center gap-1">
            <FileDown className="h-3 w-3" /> executive summary
          </div>
          <div className="text-xs text-gray-700 leading-relaxed">{data.executive_summary as string}</div>
        </div>
      )}

      <div className="space-y-2">
        {sections.map((s, i) => (
          <div key={i} className="border rounded-lg p-3">
            <div className="flex items-center gap-2 mb-1">
              <span className="text-[9px] font-bold text-gray-400 bg-gray-100 w-5 h-5 rounded flex items-center justify-center">{s.number as number}</span>
              <span className="text-xs font-semibold text-gray-800">{s.heading as string}</span>
            </div>
            <div className="text-xs text-gray-600 leading-relaxed ml-7">{s.content as string}</div>
          </div>
        ))}
      </div>

      {dataSources.length > 0 && (
        <div className="text-[9px] text-gray-400 border-t pt-2">
          data sources: {dataSources.join(", ")}
        </div>
      )}
    </div>
  );
}

function PipelinePreview({ data }: { data: Record<string, unknown> }) {
  const stages = (data.stages as Array<Record<string, unknown>>) || [];
  const stageColors: Record<string, string> = {
    collect: "bg-blue-500", validate: "bg-emerald-500", transform: "bg-violet-500",
    analyze: "bg-amber-500", aggregate: "bg-cyan-500", filter: "bg-rose-500",
    enrich: "bg-indigo-500", export: "bg-lime-500",
  };

  return (
    <div className="p-4 space-y-3 max-h-[500px] overflow-y-auto">
      <div className="flex items-center justify-between">
        <div>
          <h3 className="text-sm font-bold text-gray-900">{data.pipeline_name as string}</h3>
          <div className="flex items-center gap-2 mt-0.5">
            <span className="text-[9px] text-gray-400">{stages.length} stages</span>
            <span className="text-[9px] text-gray-400">{data.total_records as number} records</span>
            <span className="text-[9px] text-gray-400">{data.total_duration_ms as number}ms total</span>
          </div>
        </div>
        <Layers className="h-5 w-5 text-slate-500" />
      </div>

      <div className="space-y-1">
        {stages.map((stage, i) => {
          const validation = stage.validation as Record<string, unknown> | undefined;
          return (
            <div key={i} className="relative">
              {i > 0 && (
                <div className="flex justify-center py-0.5">
                  <ArrowDown className="h-3 w-3 text-gray-300" />
                </div>
              )}
              <div className="border rounded-lg p-3 bg-white">
                <div className="flex items-center gap-2 mb-1">
                  <div className={`h-2 w-2 rounded-full ${stageColors[(stage.type as string)] || "bg-gray-400"}`} />
                  <span className="text-[9px] px-1.5 py-0.5 rounded bg-gray-100 text-gray-500 font-semibold uppercase">{stage.type as string}</span>
                  <span className="text-xs font-semibold text-gray-800">{stage.name as string}</span>
                  <span className="ml-auto text-[9px] text-emerald-600 font-semibold flex items-center gap-0.5">
                    <CheckCircle2 className="h-2.5 w-2.5" /> {stage.duration_ms as number}ms
                  </span>
                </div>
                {!!stage.description && <div className="text-[10px] text-gray-500 ml-4">{stage.description as string}</div>}
                <div className="flex items-center gap-3 mt-1 ml-4 text-[9px] text-gray-400">
                  <span>{stage.records_processed as number} records</span>
                  {validation && (validation.warnings as number) > 0 && (
                    <span className="text-amber-500">{validation.warnings as number} warnings</span>
                  )}
                </div>
              </div>
            </div>
          );
        })}
      </div>

      <div className="text-[9px] text-gray-400 border-t pt-2 flex items-center justify-between">
        <span>output: {data.output_location as string}</span>
        <span>format: {data.output_format as string}</span>
      </div>
    </div>
  );
}

function BatchPreview({ data }: { data: Record<string, unknown> }) {
  const cohorts = (data.cohorts as Array<Record<string, unknown>>) || [];
  const stats = data.statistical_tests as Record<string, unknown> | undefined;

  return (
    <div className="p-4 space-y-3 max-h-[500px] overflow-y-auto">
      <div className="flex items-center justify-between">
        <div>
          <h3 className="text-sm font-bold text-gray-900">batch analysis results</h3>
          <span className="text-[9px] px-2 py-0.5 rounded-full bg-zinc-100 text-zinc-700 font-semibold">{data.analysis_type as string}</span>
        </div>
        <Target className="h-5 w-5 text-zinc-500" />
      </div>

      <div className="overflow-x-auto">
        <table className="w-full text-[10px]">
          <thead>
            <tr className="border-b">
              <th className="text-left py-1.5 pr-2 font-semibold text-gray-500">cohort</th>
              <th className="text-right py-1.5 px-2 font-semibold text-gray-500">n</th>
              <th className="text-right py-1.5 px-2 font-semibold text-gray-500">screen rate</th>
              <th className="text-right py-1.5 px-2 font-semibold text-gray-500">detect/1k</th>
              <th className="text-right py-1.5 px-2 font-semibold text-gray-500">fp rate</th>
              <th className="text-right py-1.5 pl-2 font-semibold text-gray-500">late stage</th>
            </tr>
          </thead>
          <tbody>
            {cohorts.map((c, i) => {
              const r = c.results as Record<string, number>;
              return (
                <tr key={i} className="border-b border-gray-100">
                  <td className="py-1.5 pr-2 font-medium text-gray-800">{c.name as string}</td>
                  <td className="py-1.5 px-2 text-right text-gray-600">{(c.size as number).toLocaleString()}</td>
                  <td className="py-1.5 px-2 text-right text-gray-600">{r.screening_rate}%</td>
                  <td className="py-1.5 px-2 text-right text-gray-600">{r.detection_rate_per_1000}</td>
                  <td className="py-1.5 px-2 text-right text-gray-600">{r.false_positive_rate}%</td>
                  <td className="py-1.5 pl-2 text-right text-gray-600">{r.late_stage_pct}%</td>
                </tr>
              );
            })}
          </tbody>
        </table>
      </div>

      {stats && (
        <div className="bg-gray-50 rounded-lg p-2 flex items-center gap-4 text-[9px] text-gray-500">
          <span>chi-squared p={stats.chi_square_p as number}</span>
          <span>anova f={stats.anova_f as number}</span>
          <span className={`font-semibold ${stats.significant_differences ? "text-emerald-600" : "text-amber-600"}`}>
            {stats.significant_differences ? "statistically significant" : "borderline significance"}
          </span>
        </div>
      )}
    </div>
  );
}

function BundlePreview({ data }: { data: Record<string, unknown> }) {
  const files = (data.file_manifest as Array<Record<string, unknown>>) || [];
  const instructions = (data.deployment_instructions as string[]) || [];
  const typeIcons: Record<string, React.ReactNode> = {
    component: <Layout className="h-3 w-3 text-blue-500" />,
    api: <Terminal className="h-3 w-3 text-emerald-500" />,
    config: <Circle className="h-3 w-3 text-gray-400" />,
    schema: <Layers className="h-3 w-3 text-violet-500" />,
    lib: <Code2 className="h-3 w-3 text-amber-500" />,
    test: <CheckCircle2 className="h-3 w-3 text-teal-500" />,
    docs: <FileText className="h-3 w-3 text-sky-500" />,
    deploy: <Package className="h-3 w-3 text-rose-500" />,
  };

  return (
    <div className="p-4 space-y-3 max-h-[500px] overflow-y-auto">
      <div className="flex items-center justify-between">
        <div>
          <h3 className="text-sm font-bold text-gray-900">{data.bundle_name as string}</h3>
          <div className="flex items-center gap-2 mt-0.5">
            <span className="text-[9px] px-2 py-0.5 rounded-full bg-stone-100 text-stone-700 font-semibold">{data.target_platform as string}</span>
            <span className="text-[9px] text-gray-400">{data.total_files as number} files / {data.total_size as string}</span>
          </div>
        </div>
        <Package className="h-5 w-5 text-stone-500" />
      </div>

      <div className="border rounded-lg divide-y">
        {files.map((f, i) => (
          <div key={i} className="flex items-center gap-2 px-3 py-1.5 text-[10px] hover:bg-gray-50">
            {typeIcons[(f.type as string)] || <Circle className="h-3 w-3 text-gray-300" />}
            <span className="font-mono text-gray-700 flex-1">{f.path as string}</span>
            <span className="text-gray-400">{f.size as string}</span>
          </div>
        ))}
      </div>

      <div className="bg-gray-900 rounded-lg p-3">
        <div className="text-[9px] text-gray-400 font-semibold uppercase tracking-wider mb-2">deployment</div>
        {instructions.map((cmd, i) => (
          <div key={i} className="flex items-start gap-2 text-[10px] font-mono text-gray-300 mb-1">
            <span className="text-emerald-400 select-none">$</span>
            <span>{cmd}</span>
          </div>
        ))}
      </div>
    </div>
  );
}

function WorkflowPreview({ data }: { data: Record<string, unknown> }) {
  const subtasks = (data.subtasks as Array<Record<string, unknown>>) || [];
  const totalTime = data.total_execution_time_ms as number;

  return (
    <div className="p-4 space-y-3 max-h-[500px] overflow-y-auto">
      <div className="flex items-center justify-between">
        <div>
          <h3 className="text-sm font-bold text-gray-900">autonomous workflow</h3>
          <div className="text-xs text-gray-500 mt-0.5">{data.objective as string}</div>
        </div>
        <div className="flex items-center gap-2">
          <span className="text-[9px] px-2 py-0.5 rounded-full bg-green-100 text-green-700 font-semibold">{data.estimated_complexity as string}</span>
          <span className="text-[9px] text-gray-400">{totalTime}ms</span>
        </div>
      </div>

      <div className="space-y-1">
        {subtasks.map((st, i) => (
          <div key={i} className="relative">
            {i > 0 && (
              <div className="absolute left-[11px] -top-1 w-px h-2 bg-emerald-300" />
            )}
            <div className="flex items-start gap-3 border rounded-lg p-3 bg-emerald-50/30 border-emerald-200">
              <div className="flex flex-col items-center gap-1 pt-0.5">
                <div className="h-[22px] w-[22px] rounded-full bg-emerald-500 flex items-center justify-center">
                  <CheckCircle2 className="h-3 w-3 text-white" />
                </div>
                {i < subtasks.length - 1 && <div className="w-px flex-1 bg-emerald-300 min-h-[8px]" />}
              </div>
              <div className="flex-1 min-w-0">
                <div className="flex items-center gap-2 mb-0.5">
                  <span className="text-xs font-semibold text-gray-800">{st.name as string}</span>
                  <span className="text-[9px] px-1.5 py-0.5 rounded bg-gray-100 text-gray-500 font-mono">{st.tool_to_use as string}</span>
                  <span className="ml-auto text-[9px] text-gray-400">{st.execution_time_ms as number}ms</span>
                </div>
                {!!st.description && <div className="text-[10px] text-gray-500">{st.description as string}</div>}
                <div className="text-[9px] text-emerald-600 mt-0.5">{st.output_summary as string}</div>
              </div>
            </div>
          </div>
        ))}
      </div>

      <div className="bg-emerald-50 border border-emerald-200 rounded-lg p-2 flex items-center gap-2 text-[10px]">
        <CheckCircle2 className="h-3.5 w-3.5 text-emerald-500" />
        <span className="text-emerald-700 font-semibold">workflow completed</span>
        <span className="text-gray-500 ml-auto">{data.artifacts_produced as number} artifacts produced</span>
      </div>
    </div>
  );
}

export default function AutonomousAgentPage() {
  const [messages, setMessages] = useState<Message[]>([]);
  const [input, setInput] = useState("");
  const [loading, setLoading] = useState(false);
  const [streamingTools, setStreamingTools] = useState<string[]>([]);
  const messagesEndRef = useRef<HTMLDivElement>(null);
  const inputRef = useRef<HTMLTextAreaElement>(null);

  const scrollToBottom = useCallback(() => {
    messagesEndRef.current?.scrollIntoView({ behavior: "smooth" });
  }, []);

  useEffect(() => {
    scrollToBottom();
  }, [messages, loading, scrollToBottom]);

  const sendMessage = async (text: string) => {
    if (!text.trim() || loading) return;

    const userMsg: Message = {
      id: crypto.randomUUID(),
      role: "user",
      content: text.trim(),
      timestamp: new Date(),
    };

    setMessages((prev) => [...prev, userMsg]);
    setInput("");
    setLoading(true);
    setStreamingTools([]);

    const toolAnimation = setInterval(() => {
      const toolNames = Object.keys(TOOL_META);
      setStreamingTools((prev) => {
        if (prev.length >= 4) return prev;
        const remaining = toolNames.filter((t) => !prev.includes(t));
        if (remaining.length === 0) return prev;
        return [...prev, remaining[Math.floor(Math.random() * remaining.length)]];
      });
    }, 800);

    try {
      const history = messages.slice(-10).map((m) => ({
        role: m.role,
        content: m.content,
      }));

      const res = await fetch("/api/agent", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ message: text.trim(), history }),
      });

      clearInterval(toolAnimation);
      setStreamingTools([]);

      if (!res.ok) {
        const data = await res.json();
        throw new Error(data.error || `api error ${res.status}`);
      }

      const data = await res.json();

      const assistantMsg: Message = {
        id: crypto.randomUUID(),
        role: "assistant",
        content: data.content,
        tool_calls: data.tool_calls,
        iterations: data.iterations,
        timestamp: new Date(),
      };

      setMessages((prev) => [...prev, assistantMsg]);
    } catch (err) {
      clearInterval(toolAnimation);
      setStreamingTools([]);
      const errMsg = err instanceof Error ? err.message : "unknown error";
      setMessages((prev) => [
        ...prev,
        {
          id: crypto.randomUUID(),
          role: "assistant",
          content: `agent error: ${errMsg}. make sure OPENAI_API_KEY is set in your environment.`,
          timestamp: new Date(),
        },
      ]);
    } finally {
      setLoading(false);
    }
  };

  const handleKeyDown = (e: React.KeyboardEvent) => {
    if (e.key === "Enter" && !e.shiftKey) {
      e.preventDefault();
      sendMessage(input);
    }
  };

  const hasMessages = messages.length > 0;

  return (
    <div className="flex flex-col h-[calc(100vh-4rem)]">
      <div className="border-b bg-white px-6 py-4">
        <div className="flex items-center gap-3">
          <div className="h-10 w-10 rounded-xl bg-gradient-to-br from-violet-600 to-indigo-600 flex items-center justify-center shadow-lg shadow-violet-200">
            <Bot className="h-5 w-5 text-white" />
          </div>
          <div>
            <h1 className="text-lg font-bold flex items-center gap-2">
              ScreenRoute Autonomous Agent
              <span className="text-[10px] px-2 py-0.5 rounded-full bg-violet-100 text-violet-700 font-semibold uppercase tracking-wider">
                beta
              </span>
            </h1>
            <p className="text-xs text-gray-500">
              autonomous clinical AI — runs multi-step workflows from a single message
            </p>
          </div>
          <div className="ml-auto flex items-center gap-2 text-xs text-gray-400">
            {hasMessages && (
              <button
                onClick={() => {
                  const exported = messages.map((m) => ({
                    role: m.role,
                    content: m.content,
                    tool_calls: m.tool_calls?.map((tc) => ({ name: tc.name, args: tc.args, result: JSON.parse(tc.result) })),
                    iterations: m.iterations,
                    timestamp: m.timestamp.toISOString(),
                  }));
                  downloadFile(`screenroute_session_${Date.now()}.json`, JSON.stringify(exported, null, 2));
                }}
                className="flex items-center gap-1 px-2 py-1 rounded-md bg-gray-50 text-gray-500 border border-gray-200 hover:bg-gray-100 hover:text-gray-700 transition-colors"
              >
                <Download className="h-3 w-3" />
                <span>export session</span>
              </button>
            )}
            <div className="flex items-center gap-1 px-2 py-1 rounded-md bg-emerald-50 text-emerald-600 border border-emerald-200">
              <Activity className="h-3 w-3" />
              <span>19 tools available</span>
            </div>
            <div className="flex items-center gap-1 px-2 py-1 rounded-md bg-violet-50 text-violet-600 border border-violet-200">
              <Brain className="h-3 w-3" />
              <span>agentic loop</span>
            </div>
          </div>
        </div>
      </div>

      <div className="flex-1 overflow-y-auto">
        {!hasMessages ? (
          <div className="flex flex-col items-center justify-center h-full px-6">
            <div className="text-center mb-8">
              <div className="h-16 w-16 rounded-2xl bg-gradient-to-br from-violet-600 to-indigo-600 flex items-center justify-center mx-auto mb-4 shadow-xl shadow-violet-200">
                <Sparkles className="h-8 w-8 text-white" />
              </div>
              <h2 className="text-xl font-bold text-gray-900 mb-2">
                what should i work on?
              </h2>
              <p className="text-sm text-gray-500 max-w-lg">
                describe any clinical task. i&apos;ll autonomously run analyses, create interactive
                features, deploy surveys, build education modules, compile PDF reports,
                run data pipelines, execute multi-step workflows, and export deployment-ready code.
              </p>
            </div>

            <div className="grid grid-cols-1 md:grid-cols-2 gap-3 max-w-3xl w-full">
              {STARTER_PROMPTS.map((sp) => (
                <button
                  key={sp.title}
                  onClick={() => sendMessage(sp.prompt)}
                  className="group text-left border rounded-xl p-4 hover:shadow-lg hover:border-violet-300 transition-all duration-200 bg-white"
                >
                  <div className="flex items-start gap-3">
                    <div className={`h-9 w-9 rounded-lg bg-gradient-to-br ${sp.color} flex items-center justify-center text-white flex-shrink-0`}>
                      {sp.icon}
                    </div>
                    <div className="min-w-0">
                      <div className="font-semibold text-sm text-gray-900 group-hover:text-violet-700 transition-colors">
                        {sp.title}
                      </div>
                      <div className="text-xs text-gray-500 mt-0.5">{sp.desc}</div>
                    </div>
                    <ArrowRight className="h-4 w-4 text-gray-300 group-hover:text-violet-500 transition-colors flex-shrink-0 mt-1" />
                  </div>
                </button>
              ))}
            </div>

            <div className="mt-8 max-w-3xl w-full">
              <div className="text-[10px] uppercase tracking-wider text-gray-400 font-semibold mb-2 text-center">
                available tools
              </div>
              <div className="flex flex-wrap justify-center gap-2">
                {Object.entries(TOOL_META).map(([key, meta]) => (
                  <div
                    key={key}
                    className={`flex items-center gap-1.5 px-2.5 py-1 rounded-md border text-xs ${meta.color}`}
                  >
                    {meta.icon}
                    <span>{meta.label}</span>
                  </div>
                ))}
              </div>
            </div>
          </div>
        ) : (
          <div className="max-w-3xl mx-auto px-4 py-6 space-y-6">
            {messages.map((msg) => (
              <div key={msg.id} className={`flex gap-3 ${msg.role === "user" ? "justify-end" : ""}`}>
                {msg.role === "assistant" && (
                  <div className="h-8 w-8 rounded-lg bg-gradient-to-br from-violet-600 to-indigo-600 flex items-center justify-center flex-shrink-0">
                    <Bot className="h-4 w-4 text-white" />
                  </div>
                )}

                <div className={`max-w-[85%] ${msg.role === "user" ? "order-first" : ""}`}>
                  {msg.tool_calls && msg.tool_calls.length > 0 && (
                    <div className="mb-3 space-y-2">
                      <div className="flex items-center gap-1.5 text-[10px] text-gray-400 uppercase tracking-wider font-semibold mb-1">
                        <Zap className="h-3 w-3" />
                        <span>
                          {msg.tool_calls.length} tool{msg.tool_calls.length > 1 ? "s" : ""} executed
                          {msg.iterations ? ` in ${msg.iterations} iterations` : ""}
                        </span>
                      </div>
                      <div className="grid gap-1.5">
                        {msg.tool_calls.map((tc, i) => (
                          <ToolCallCard key={i} tool={tc} />
                        ))}
                      </div>
                    </div>
                  )}

                  <div
                    className={
                      msg.role === "user"
                        ? "bg-violet-600 text-white px-4 py-3 rounded-2xl rounded-tr-md text-sm"
                        : "bg-gray-50 border px-4 py-3 rounded-2xl rounded-tl-md text-sm text-gray-800 leading-relaxed"
                    }
                  >
                    <div className="whitespace-pre-wrap">{msg.content}</div>
                  </div>

                  <div className="text-[10px] text-gray-400 mt-1 px-1">
                    {msg.timestamp.toLocaleTimeString()}
                  </div>
                </div>

                {msg.role === "user" && (
                  <div className="h-8 w-8 rounded-lg bg-gray-200 flex items-center justify-center flex-shrink-0">
                    <User className="h-4 w-4 text-gray-600" />
                  </div>
                )}
              </div>
            ))}

            {loading && (
              <div className="flex gap-3">
                <div className="h-8 w-8 rounded-lg bg-gradient-to-br from-violet-600 to-indigo-600 flex items-center justify-center flex-shrink-0">
                  <Bot className="h-4 w-4 text-white" />
                </div>
                <div className="space-y-2">
                  <div className="flex items-center gap-2 text-xs text-violet-600">
                    <Loader2 className="h-3.5 w-3.5 animate-spin" />
                    <span className="font-medium">working autonomously...</span>
                  </div>
                  {streamingTools.length > 0 && (
                    <div className="space-y-1.5">
                      {streamingTools.map((toolName) => {
                        const meta = TOOL_META[toolName];
                        if (!meta) return null;
                        return (
                          <div
                            key={toolName}
                            className={`flex items-center gap-2 px-3 py-1.5 rounded-md border text-xs animate-pulse ${meta.color}`}
                          >
                            {meta.icon}
                            <span>running {meta.label.toLowerCase()}...</span>
                          </div>
                        );
                      })}
                    </div>
                  )}
                </div>
              </div>
            )}

            <div ref={messagesEndRef} />
          </div>
        )}
      </div>

      <div className="border-t bg-white px-4 py-3">
        <div className="max-w-3xl mx-auto">
          <div className="flex items-end gap-2">
            <div className="flex-1 relative">
              <textarea
                ref={inputRef}
                value={input}
                onChange={(e) => setInput(e.target.value)}
                onKeyDown={handleKeyDown}
                placeholder="describe what you need — the agent will autonomously run the right tools..."
                rows={1}
                className="w-full resize-none rounded-xl border border-gray-300 px-4 py-3 pr-12 text-sm focus:outline-none focus:ring-2 focus:ring-violet-500 focus:border-transparent placeholder:text-gray-400"
                style={{ minHeight: "48px", maxHeight: "120px" }}
                onInput={(e) => {
                  const t = e.currentTarget;
                  t.style.height = "auto";
                  t.style.height = Math.min(t.scrollHeight, 120) + "px";
                }}
              />
            </div>
            <button
              onClick={() => sendMessage(input)}
              disabled={!input.trim() || loading}
              className="h-12 w-12 rounded-xl bg-violet-600 text-white flex items-center justify-center hover:bg-violet-700 disabled:opacity-40 disabled:cursor-not-allowed transition-colors shadow-lg shadow-violet-200"
            >
              {loading ? <Loader2 className="h-5 w-5 animate-spin" /> : <Send className="h-5 w-5" />}
            </button>
          </div>
          <div className="flex items-center justify-between mt-2 text-[10px] text-gray-400 px-1">
            <span>
              powered by gpt-4o-mini with autonomous tool use -- 19 tools -- creates live content with deployment code -- not for clinical decisions
            </span>
            <span>
              shift+enter for new line
            </span>
          </div>
        </div>
      </div>
    </div>
  );
}
