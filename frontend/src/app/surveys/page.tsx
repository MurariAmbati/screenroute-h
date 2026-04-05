// made by murari ambati
"use client";

import { useState, useMemo } from "react";
import { AIInsightsPanel } from "@/components/ai-insights-panel";
import {
  ClipboardList, CheckCircle2, Clock, AlertTriangle, ChevronRight,
  ChevronLeft, BarChart3, RotateCcw, Star, Send,
} from "lucide-react";

/* ── validated survey instruments ── */
const SURVEYS = [
  {
    id: "phq4",
    name: "PHQ-4 Distress Screen",
    category: "Mental Health",
    estimatedMinutes: 1,
    description: "Ultra-brief validated screener for anxiety and depression (Kroenke et al., 2009). Identifies patients needing psycho-oncology referral.",
    questions: [
      { id: "q1", text: "Feeling nervous, anxious, or on edge", scale: "frequency" },
      { id: "q2", text: "Not being able to stop or control worrying", scale: "frequency" },
      { id: "q3", text: "Little interest or pleasure in doing things", scale: "frequency" },
      { id: "q4", text: "Feeling down, depressed, or hopeless", scale: "frequency" },
    ],
    scoring: (answers: Record<string, number>) => {
      const total = Object.values(answers).reduce((a, b) => a + b, 0);
      const anxiety = (answers["q1"] || 0) + (answers["q2"] || 0);
      const depression = (answers["q3"] || 0) + (answers["q4"] || 0);
      return {
        total,
        subscales: { anxiety, depression },
        severity: total <= 2 ? "normal" : total <= 5 ? "mild" : total <= 8 ? "moderate" : "severe",
        flags: [
          ...(anxiety >= 3 ? ["GAD-7 follow-up recommended"] : []),
          ...(depression >= 3 ? ["PHQ-9 follow-up recommended"] : []),
          ...(total >= 6 ? ["consider psycho-oncology referral"] : []),
        ],
      };
    },
  },
  {
    id: "bcs",
    name: "Breast Cancer Screening Anxiety",
    category: "Screening Experience",
    estimatedMinutes: 2,
    description: "Measures screening-specific anxiety, pain anticipation, and procedural concerns. Adapted from the Psychological Consequences Questionnaire (PCQ).",
    questions: [
      { id: "q1", text: "I worry about what the screening results will show", scale: "agreement" },
      { id: "q2", text: "I feel anxious about the mammography procedure itself", scale: "agreement" },
      { id: "q3", text: "I am concerned about radiation exposure from screening", scale: "agreement" },
      { id: "q4", text: "Waiting for results causes me significant distress", scale: "agreement" },
      { id: "q5", text: "I have delayed or avoided screening due to fear", scale: "agreement" },
      { id: "q6", text: "I feel well-informed about what to expect during screening", scale: "agreement_reversed" },
      { id: "q7", text: "I trust that my screening results will be interpreted accurately", scale: "agreement_reversed" },
    ],
    scoring: (answers: Record<string, number>) => {
      const reversed = ["q6", "q7"];
      let total = 0;
      Object.entries(answers).forEach(([k, v]) => {
        total += reversed.includes(k) ? 4 - v : v;
      });
      return {
        total,
        subscales: {
          procedural_anxiety: (answers["q1"] || 0) + (answers["q2"] || 0) + (answers["q3"] || 0),
          result_anxiety: (answers["q4"] || 0) + (answers["q5"] || 0),
          confidence: (4 - (answers["q6"] || 0)) + (4 - (answers["q7"] || 0)),
        },
        severity: total <= 7 ? "low" : total <= 14 ? "moderate" : total <= 21 ? "high" : "very high",
        flags: [
          ...(answers["q5"] >= 3 ? ["screening avoidance behavior detected"] : []),
          ...(total >= 18 ? ["consider pre-screening counseling"] : []),
        ],
      };
    },
  },
  {
    id: "facit",
    name: "FACIT Breast Cancer QoL",
    category: "Quality of Life",
    estimatedMinutes: 3,
    description: "Abbreviated Functional Assessment of Chronic Illness Therapy for breast cancer — physical, social, emotional, and functional well-being domains.",
    questions: [
      { id: "q1", text: "I have a lack of energy", scale: "frequency" },
      { id: "q2", text: "I am bothered by side effects of treatment", scale: "frequency" },
      { id: "q3", text: "I feel close to my friends", scale: "frequency_reversed" },
      { id: "q4", text: "I get emotional support from my family", scale: "frequency_reversed" },
      { id: "q5", text: "I feel sad", scale: "frequency" },
      { id: "q6", text: "I am satisfied with how I am coping", scale: "frequency_reversed" },
      { id: "q7", text: "I am able to work (including at home)", scale: "frequency_reversed" },
      { id: "q8", text: "I am sleeping well", scale: "frequency_reversed" },
      { id: "q9", text: "I worry about dying", scale: "frequency" },
      { id: "q10", text: "I am content with the quality of my life right now", scale: "frequency_reversed" },
    ],
    scoring: (answers: Record<string, number>) => {
      const reversed = ["q3", "q4", "q6", "q7", "q8", "q10"];
      let total = 0;
      Object.entries(answers).forEach(([k, v]) => {
        total += reversed.includes(k) ? 4 - v : v;
      });
      const wellbeing = 40 - total;
      return {
        total: wellbeing,
        subscales: {
          physical: 8 - ((answers["q1"] || 0) + (answers["q2"] || 0)),
          social: (answers["q3"] || 0) + (answers["q4"] || 0),
          emotional: 8 - ((answers["q5"] || 0) + (answers["q9"] || 0)),
          functional: (answers["q7"] || 0) + (answers["q8"] || 0) + (answers["q10"] || 0),
        },
        severity: wellbeing >= 30 ? "good" : wellbeing >= 20 ? "fair" : wellbeing >= 10 ? "poor" : "very poor",
        flags: [
          ...(answers["q9"] >= 3 ? ["death anxiety — consider supportive care"] : []),
          ...(wellbeing < 15 ? ["low QoL — multidisciplinary review recommended"] : []),
        ],
      };
    },
  },
  {
    id: "sdm",
    name: "Shared Decision-Making (SDM-Q-9)",
    category: "Care Quality",
    estimatedMinutes: 2,
    description: "Validated 9-item questionnaire measuring the patient's perspective on shared decision-making during screening consultations (Kriston et al., 2010).",
    questions: [
      { id: "q1", text: "My doctor made clear that a decision needs to be made about my screening", scale: "agreement" },
      { id: "q2", text: "My doctor wanted to know exactly how I want to be involved in making the decision", scale: "agreement" },
      { id: "q3", text: "My doctor told me that there are different options for screening", scale: "agreement" },
      { id: "q4", text: "My doctor precisely explained the advantages and disadvantages of the options", scale: "agreement" },
      { id: "q5", text: "My doctor helped me understand all the information", scale: "agreement" },
      { id: "q6", text: "My doctor asked me which option I prefer", scale: "agreement" },
      { id: "q7", text: "My doctor and I thoroughly weighed the options", scale: "agreement" },
      { id: "q8", text: "My doctor and I selected a screening option together", scale: "agreement" },
      { id: "q9", text: "My doctor and I reached an agreement on how to proceed", scale: "agreement" },
    ],
    scoring: (answers: Record<string, number>) => {
      const total = Object.values(answers).reduce((a, b) => a + b, 0);
      const normalized = Math.round((total / 36) * 100);
      return {
        total: normalized,
        subscales: {
          information: (answers["q3"] || 0) + (answers["q4"] || 0) + (answers["q5"] || 0),
          involvement: (answers["q1"] || 0) + (answers["q2"] || 0) + (answers["q6"] || 0),
          agreement: (answers["q7"] || 0) + (answers["q8"] || 0) + (answers["q9"] || 0),
        },
        severity: normalized >= 75 ? "excellent" : normalized >= 50 ? "adequate" : normalized >= 25 ? "below standard" : "poor",
        flags: [
          ...(normalized < 40 ? ["SDM quality below threshold — review consultation process"] : []),
          ...(answers["q4"] <= 1 ? ["inadequate explanation of options"] : []),
        ],
      };
    },
  },
];

const FREQUENCY_LABELS = ["Not at all", "Several days", "More than half", "Nearly every day"];
const AGREEMENT_LABELS = ["Completely disagree", "Somewhat disagree", "Somewhat agree", "Completely agree"];

const COMPLETED_HISTORY = [
  { survey: "PHQ-4", date: "2026-03-10", score: 3, severity: "mild" },
  { survey: "Screening Anxiety", date: "2026-02-18", score: 11, severity: "moderate" },
  { survey: "FACIT QoL", date: "2026-01-22", score: 28, severity: "good" },
  { survey: "SDM-Q-9", date: "2025-12-15", score: 72, severity: "adequate" },
  { survey: "PHQ-4", date: "2025-11-05", score: 5, severity: "mild" },
  { survey: "FACIT QoL", date: "2025-09-20", score: 32, severity: "good" },
];

export default function SurveysPage() {
  const [activeSurvey, setActiveSurvey] = useState<string | null>(null);
  const [currentQ, setCurrentQ] = useState(0);
  const [answers, setAnswers] = useState<Record<string, number>>({});
  const [completed, setCompleted] = useState(false);
  const [tab, setTab] = useState<"available" | "history" | "results">("available");

  const survey = SURVEYS.find(s => s.id === activeSurvey);
  const question = survey?.questions[currentQ];

  const results = useMemo(() => {
    if (!survey || !completed) return null;
    return survey.scoring(answers);
  }, [survey, completed, answers]);

  const getLabels = (scale: string) => {
    if (scale.startsWith("frequency")) return FREQUENCY_LABELS;
    return AGREEMENT_LABELS;
  };

  const handleAnswer = (value: number) => {
    if (!question) return;
    const updated = { ...answers, [question.id]: value };
    setAnswers(updated);
    if (survey && currentQ < survey.questions.length - 1) {
      setCurrentQ(currentQ + 1);
    } else {
      setCompleted(true);
    }
  };

  const startSurvey = (id: string) => {
    setActiveSurvey(id);
    setCurrentQ(0);
    setAnswers({});
    setCompleted(false);
    setTab("results");
  };

  const resetSurvey = () => {
    setActiveSurvey(null);
    setCompleted(false);
    setAnswers({});
    setCurrentQ(0);
    setTab("available");
  };

  const severityColor = (s: string) => {
    const map: Record<string, string> = {
      normal: "text-green-600", low: "text-green-600", good: "text-green-600", excellent: "text-green-600",
      mild: "text-yellow-600", moderate: "text-yellow-600", fair: "text-yellow-600", adequate: "text-blue-600",
      high: "text-orange-600", severe: "text-red-600", "very high": "text-red-600",
      poor: "text-red-600", "very poor": "text-red-600", "below standard": "text-orange-600",
    };
    return map[s] || "text-gray-600";
  };

  const progress = survey ? Math.round(((completed ? survey.questions.length : currentQ) / survey.questions.length) * 100) : 0;

  return (
    <div className="container mx-auto px-4 py-8">
      <div className="max-w-5xl mx-auto">
        <div className="mb-6">
          <h1 className="text-2xl font-bold flex items-center gap-2">
            <ClipboardList className="h-6 w-6 text-emerald-600" />
            Patient-Reported Outcome Surveys
          </h1>
          <p className="text-sm text-gray-500 mt-1">
            Validated PRO instruments for screening anxiety, quality of life, distress, and shared decision-making quality
          </p>
        </div>

        {/* Stats cards */}
        <div className="grid grid-cols-4 gap-3 mb-6">
          <div className="p-3 bg-white rounded-lg border border-gray-200 text-center">
            <div className="text-2xl font-bold text-emerald-600">{SURVEYS.length}</div>
            <div className="text-xs text-gray-500">Available Surveys</div>
          </div>
          <div className="p-3 bg-white rounded-lg border border-gray-200 text-center">
            <div className="text-2xl font-bold text-blue-600">{COMPLETED_HISTORY.length}</div>
            <div className="text-xs text-gray-500">Completed</div>
          </div>
          <div className="p-3 bg-white rounded-lg border border-gray-200 text-center">
            <div className="text-2xl font-bold text-yellow-600">2</div>
            <div className="text-xs text-gray-500">Due This Month</div>
          </div>
          <div className="p-3 bg-white rounded-lg border border-gray-200 text-center">
            <div className="text-2xl font-bold text-purple-600">87%</div>
            <div className="text-xs text-gray-500">Completion Rate</div>
          </div>
        </div>

        {/* Tabs */}
        <div className="flex gap-1 mb-6">
          {(["available", "history", "results"] as const).map(t => (
            <button key={t} onClick={() => { if (!activeSurvey || t !== "results") setTab(t); }}
              className={`px-4 py-2 text-sm rounded-lg capitalize ${tab === t ? "bg-emerald-600 text-white" : "bg-white border border-gray-200 hover:bg-gray-50"}`}>
              {t === "results" && activeSurvey ? (completed ? "Results" : "In Progress") : t}
            </button>
          ))}
        </div>

        <div className="grid grid-cols-12 gap-6">
          <div className="col-span-8">
            {/* Available surveys */}
            {tab === "available" && (
              <div className="space-y-3">
                {SURVEYS.map(s => (
                  <div key={s.id} className="p-4 bg-white rounded-lg border border-gray-200 hover:border-gray-400 transition-colors">
                    <div className="flex items-start justify-between mb-2">
                      <div>
                        <div className="flex items-center gap-2">
                          <h3 className="font-semibold text-sm">{s.name}</h3>
                          <span className="text-[10px] px-2 py-0.5 bg-emerald-100 text-emerald-700 rounded-full">{s.category}</span>
                        </div>
                        <p className="text-xs text-gray-500 mt-1 max-w-lg">{s.description}</p>
                      </div>
                      <button onClick={() => startSurvey(s.id)}
                        className="px-3 py-1.5 bg-emerald-600 text-white text-xs rounded-lg hover:bg-emerald-700 flex items-center gap-1">
                        Start <ChevronRight className="h-3 w-3" />
                      </button>
                    </div>
                    <div className="flex gap-4 text-[10px] text-gray-500 mt-2">
                      <span className="flex items-center gap-1"><Clock className="h-3 w-3" /> ~{s.estimatedMinutes} min</span>
                      <span>{s.questions.length} questions</span>
                    </div>
                  </div>
                ))}
              </div>
            )}

            {/* History */}
            {tab === "history" && (
              <div className="bg-white rounded-lg border border-gray-200 overflow-hidden">
                <table className="w-full text-sm">
                  <thead>
                    <tr className="bg-gray-50">
                      <th className="text-left p-3 font-medium text-gray-600">Survey</th>
                      <th className="text-left p-3 font-medium text-gray-600">Date</th>
                      <th className="text-right p-3 font-medium text-gray-600">Score</th>
                      <th className="text-right p-3 font-medium text-gray-600">Severity</th>
                    </tr>
                  </thead>
                  <tbody>
                    {COMPLETED_HISTORY.map((h, i) => (
                      <tr key={i} className="border-t border-gray-100 hover:bg-gray-50">
                        <td className="p-3 font-medium">{h.survey}</td>
                        <td className="p-3 text-gray-500">{h.date}</td>
                        <td className="p-3 text-right font-mono">{h.score}</td>
                        <td className={`p-3 text-right capitalize ${severityColor(h.severity)}`}>{h.severity}</td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            )}

            {/* Active survey / Results */}
            {tab === "results" && survey && !completed && (
              <div className="bg-white rounded-lg border border-gray-200 p-6">
                <div className="flex items-center justify-between mb-4">
                  <h3 className="font-semibold">{survey.name}</h3>
                  <button onClick={resetSurvey} className="text-xs text-gray-500 hover:text-gray-700 flex items-center gap-1">
                    <RotateCcw className="h-3 w-3" /> Cancel
                  </button>
                </div>

                {/* Progress bar */}
                <div className="mb-6">
                  <div className="flex justify-between text-xs text-gray-500 mb-1">
                    <span>Question {currentQ + 1} of {survey.questions.length}</span>
                    <span>{progress}%</span>
                  </div>
                  <div className="h-2 bg-gray-100 rounded-full overflow-hidden">
                    <div className="h-full bg-emerald-500 rounded-full transition-all" style={{ width: `${progress}%` }} />
                  </div>
                </div>

                {/* Question */}
                {question && (
                  <div className="text-center py-8">
                    <p className="text-lg font-medium mb-8">{question.text}</p>
                    <div className="flex flex-col gap-2 max-w-md mx-auto">
                      {getLabels(question.scale).map((label, i) => (
                        <button key={i} onClick={() => handleAnswer(i)}
                          className={`p-3 rounded-lg border text-sm text-left transition-colors hover:border-emerald-400 hover:bg-emerald-50 ${answers[question.id] === i ? "border-emerald-500 bg-emerald-50" : "border-gray-200"}`}>
                          <div className="flex items-center gap-3">
                            <div className="flex gap-0.5">
                              {Array.from({ length: i + 1 }).map((_, j) => (
                                <Star key={j} className="h-3 w-3 text-emerald-500 fill-emerald-500" />
                              ))}
                            </div>
                            {label}
                          </div>
                        </button>
                      ))}
                    </div>
                    {currentQ > 0 && (
                      <button onClick={() => setCurrentQ(currentQ - 1)}
                        className="mt-6 text-sm text-gray-500 hover:text-gray-700 flex items-center gap-1 mx-auto">
                        <ChevronLeft className="h-3 w-3" /> Previous question
                      </button>
                    )}
                  </div>
                )}
              </div>
            )}

            {/* Results display */}
            {tab === "results" && survey && completed && results && (
              <div className="space-y-4">
                <div className="bg-white rounded-lg border border-gray-200 p-6">
                  <div className="flex items-center justify-between mb-4">
                    <h3 className="font-semibold flex items-center gap-2">
                      <CheckCircle2 className="h-5 w-5 text-emerald-600" />
                      {survey.name} — Complete
                    </h3>
                    <button onClick={resetSurvey} className="text-xs text-gray-500 hover:text-gray-700 flex items-center gap-1">
                      <RotateCcw className="h-3 w-3" /> New Survey
                    </button>
                  </div>

                  {/* Score */}
                  <div className="text-center py-4 mb-4 bg-gray-50 rounded-lg">
                    <div className="text-4xl font-bold text-gray-900">{results.total}</div>
                    <div className={`text-sm font-semibold capitalize mt-1 ${severityColor(results.severity)}`}>
                      {results.severity}
                    </div>
                  </div>

                  {/* Subscales */}
                  <div className="grid grid-cols-2 gap-3 mb-4">
                    {Object.entries(results.subscales).map(([key, val]) => (
                      <div key={key} className="p-3 bg-gray-50 rounded-lg">
                        <div className="text-[10px] text-gray-500 capitalize">{key.replace(/_/g, " ")}</div>
                        <div className="text-lg font-bold">{val as number}</div>
                      </div>
                    ))}
                  </div>

                  {/* Flags */}
                  {results.flags.length > 0 && (
                    <div className="space-y-2">
                      <h4 className="text-xs font-semibold text-gray-600 uppercase">Clinical Flags</h4>
                      {results.flags.map((f, i) => (
                        <div key={i} className="flex items-center gap-2 p-2 bg-amber-50 border border-amber-200 rounded-lg text-xs text-amber-800">
                          <AlertTriangle className="h-3.5 w-3.5 text-amber-600 flex-shrink-0" />
                          {f}
                        </div>
                      ))}
                    </div>
                  )}

                  <button className="mt-4 w-full py-2 bg-emerald-600 text-white rounded-lg text-sm flex items-center justify-center gap-2 hover:bg-emerald-700">
                    <Send className="h-3.5 w-3.5" /> Submit to Care Team
                  </button>
                </div>
              </div>
            )}
          </div>

          {/* Right sidebar */}
          <div className="col-span-4 space-y-4">
            {/* Trend chart placeholder */}
            <div className="p-4 bg-white rounded-lg border border-gray-200">
              <h4 className="text-xs font-semibold text-gray-600 uppercase mb-3 flex items-center gap-1">
                <BarChart3 className="h-3.5 w-3.5" /> Score Trends
              </h4>
              <div className="space-y-2">
                {["PHQ-4", "Screening Anxiety", "FACIT QoL"].map(name => {
                  const hist = COMPLETED_HISTORY.filter(h => h.survey === name);
                  return (
                    <div key={name} className="text-xs">
                      <div className="flex justify-between mb-0.5">
                        <span className="text-gray-600">{name}</span>
                        <span className="font-mono">{hist[0]?.score ?? "—"}</span>
                      </div>
                      <div className="h-1.5 bg-gray-100 rounded-full overflow-hidden">
                        <div className="h-full bg-emerald-500 rounded-full" style={{ width: `${Math.min((hist[0]?.score || 0) * 3, 100)}%` }} />
                      </div>
                    </div>
                  );
                })}
              </div>
            </div>

            {/* Schedule info */}
            <div className="p-4 bg-white rounded-lg border border-gray-200">
              <h4 className="text-xs font-semibold text-gray-600 uppercase mb-3">Upcoming</h4>
              <div className="space-y-2 text-xs">
                <div className="flex items-center justify-between p-2 bg-yellow-50 border border-yellow-200 rounded">
                  <span>PHQ-4 Recheck</span>
                  <span className="text-yellow-700">Due Mar 30</span>
                </div>
                <div className="flex items-center justify-between p-2 bg-gray-50 border border-gray-200 rounded">
                  <span>FACIT QoL</span>
                  <span className="text-gray-500">Due Apr 22</span>
                </div>
              </div>
            </div>

            <AIInsightsPanel
              feature="Patient-Reported Outcome Surveys"
              prompt={`Analyze the patient's PRO survey history and provide clinical guidance:

Survey completion history: ${JSON.stringify(COMPLETED_HISTORY)}
Current active survey: ${activeSurvey || "none"}
${results ? `Latest results: score=${results.total}, severity=${results.severity}, flags=${results.flags.join("; ")}` : ""}

Provide:
1. LONGITUDINAL TREND ANALYSIS: assess trajectory of distress and QoL scores over time, identify worsening or improving patterns
2. CLINICAL SIGNIFICANCE: which scores warrant immediate clinical attention based on validated cutoffs
3. SCREENING ADHERENCE RISK: based on anxiety scores, estimate probability of screening avoidance behavior
4. INTERVENTION RECOMMENDATIONS: evidence-based interventions matched to score severity (CBT referral thresholds, pharmacotherapy indications, supportive care)
5. SDM QUALITY METRICS: compare shared decision-making scores to published benchmarks (mean SDM-Q-9 in breast screening = 65-75%)`}
            />
          </div>
        </div>
      </div>
    </div>
  );
}
