// made by murari ambati
"use client";

import { useState } from "react";
import { AIInsightsPanel } from "@/components/ai-insights-panel";

interface WorkflowInstance {
  id: string;
  workflow_name: string;
  patient_id: string;
  current_step: string;
  status: "active" | "completed" | "paused" | "error";
  started_at: string;
  steps_completed: number;
  total_steps: number;
  assigned_to: string;
  priority: "routine" | "urgent" | "stat";
}

interface WorkflowTask {
  id: string;
  title: string;
  description: string;
  assigned_to: string;
  due_date: string;
  status: "pending" | "in_progress" | "completed" | "overdue";
  workflow_id: string;
  patient_id: string;
  priority: "routine" | "urgent" | "stat";
}

const DEMO_WORKFLOWS: WorkflowInstance[] = [
  { id: "wf-001", workflow_name: "Screening Follow-up", patient_id: "PT-1234", current_step: "Diagnostic Imaging", status: "active", started_at: "2024-03-01", steps_completed: 3, total_steps: 8, assigned_to: "Dr. Garcia", priority: "urgent" },
  { id: "wf-002", workflow_name: "High-Risk Pathway", patient_id: "PT-5678", current_step: "Genetic Counseling", status: "active", started_at: "2024-03-05", steps_completed: 2, total_steps: 12, assigned_to: "Dr. Smith", priority: "routine" },
  { id: "wf-003", workflow_name: "Screening Follow-up", patient_id: "PT-9012", current_step: "Biopsy Review", status: "paused", started_at: "2024-02-15", steps_completed: 5, total_steps: 8, assigned_to: "Dr. Johnson", priority: "stat" },
  { id: "wf-004", workflow_name: "Screening Follow-up", patient_id: "PT-3456", current_step: "Results Communication", status: "completed", started_at: "2024-01-20", steps_completed: 8, total_steps: 8, assigned_to: "Dr. Garcia", priority: "routine" },
  { id: "wf-005", workflow_name: "High-Risk Pathway", patient_id: "PT-7890", current_step: "Risk Assessment", status: "active", started_at: "2024-03-10", steps_completed: 1, total_steps: 12, assigned_to: "Dr. Smith", priority: "routine" },
];

const DEMO_TASKS: WorkflowTask[] = [
  { id: "t-1", title: "Schedule diagnostic ultrasound", description: "BI-RADS 0 callback — arrange diagnostic workup", assigned_to: "Dr. Garcia", due_date: "2024-03-18", status: "in_progress", workflow_id: "wf-001", patient_id: "PT-1234", priority: "urgent" },
  { id: "t-2", title: "Review pathology report", description: "Core biopsy results pending pathology review", assigned_to: "Dr. Johnson", due_date: "2024-03-12", status: "overdue", workflow_id: "wf-003", patient_id: "PT-9012", priority: "stat" },
  { id: "t-3", title: "Genetic counseling session", description: "Pre-test genetic counseling for multi-gene panel", assigned_to: "Dr. Smith", due_date: "2024-03-20", status: "pending", workflow_id: "wf-002", patient_id: "PT-5678", priority: "routine" },
  { id: "t-4", title: "Complete risk calculator", description: "Tyrer-Cuzick model with updated family history", assigned_to: "Dr. Smith", due_date: "2024-03-22", status: "pending", workflow_id: "wf-005", patient_id: "PT-7890", priority: "routine" },
];

const statusColors = {
  active: "bg-blue-100 text-blue-600",
  completed: "bg-green-100 text-green-600",
  paused: "bg-yellow-100 text-yellow-600",
  error: "bg-red-100 text-red-600",
};

const priorityColors = {
  routine: "text-gray-500",
  urgent: "text-orange-600",
  stat: "text-red-600",
};

const taskStatusColors = {
  pending: "bg-gray-700",
  in_progress: "bg-blue-800",
  completed: "bg-green-800",
  overdue: "bg-red-800",
};

export default function WorkflowDashboard() {
  const [workflows] = useState<WorkflowInstance[]>(DEMO_WORKFLOWS);
  const [tasks] = useState<WorkflowTask[]>(DEMO_TASKS);
  const [filter, setFilter] = useState<"all" | "active" | "completed" | "paused">("all");
  const [selectedWorkflow, setSelectedWorkflow] = useState<WorkflowInstance | null>(null);

  const filteredWorkflows = filter === "all"
    ? workflows
    : workflows.filter((w) => w.status === filter);

  const activeCount = workflows.filter((w) => w.status === "active").length;
  const overdueTasks = tasks.filter((t) => t.status === "overdue").length;

  return (
    <div className="container mx-auto px-4 py-8">
      <div className="max-w-7xl mx-auto">
        <h1 className="text-2xl font-bold mb-1">Workflow Management</h1>
        <p className="text-gray-500 text-sm mb-6">
          Clinical workflow orchestration and task tracking
        </p>

        {/* Stats */}
        <div className="grid grid-cols-4 gap-4 mb-6">
          <div className="p-4 bg-white rounded-lg border border-gray-200 text-center">
            <div className="text-2xl font-bold text-blue-600">{activeCount}</div>
            <div className="text-xs text-gray-500">Active Workflows</div>
          </div>
          <div className="p-4 bg-white rounded-lg border border-gray-200 text-center">
            <div className="text-2xl font-bold text-yellow-600">{tasks.filter((t) => t.status === "pending").length}</div>
            <div className="text-xs text-gray-500">Pending Tasks</div>
          </div>
          <div className="p-4 bg-white rounded-lg border border-gray-200 text-center">
            <div className="text-2xl font-bold text-red-600">{overdueTasks}</div>
            <div className="text-xs text-gray-500">Overdue</div>
          </div>
          <div className="p-4 bg-white rounded-lg border border-gray-200 text-center">
            <div className="text-2xl font-bold text-green-600">
              {workflows.filter((w) => w.status === "completed").length}
            </div>
            <div className="text-xs text-gray-500">Completed</div>
          </div>
        </div>

        <div className="grid grid-cols-12 gap-6">
          {/* Workflows */}
          <div className="col-span-7 space-y-4">
            <div className="flex items-center justify-between">
              <h2 className="text-lg font-semibold">Workflows</h2>
              <div className="flex gap-1">
                {(["all", "active", "paused", "completed"] as const).map((f) => (
                  <button
                    key={f}
                    onClick={() => setFilter(f)}
                    className={`px-3 py-1 text-xs rounded ${
                      filter === f ? "bg-blue-600" : "bg-gray-100 hover:bg-gray-200"
                    }`}
                  >
                    {f.charAt(0).toUpperCase() + f.slice(1)}
                  </button>
                ))}
              </div>
            </div>

            {filteredWorkflows.map((wf) => (
              <div
                key={wf.id}
                onClick={() => setSelectedWorkflow(selectedWorkflow?.id === wf.id ? null : wf)}
                className={`p-4 bg-white rounded-lg border cursor-pointer transition-colors ${
                  selectedWorkflow?.id === wf.id
                    ? "border-blue-600"
                    : "border-gray-200 hover:border-gray-300"
                }`}
              >
                <div className="flex items-start justify-between mb-2">
                  <div>
                    <div className="flex items-center gap-2">
                      <h3 className="text-sm font-semibold">{wf.workflow_name}</h3>
                      <span className={`text-[10px] px-1.5 py-0.5 rounded-full ${statusColors[wf.status]}`}>
                        {wf.status}
                      </span>
                      <span className={`text-[10px] font-semibold ${priorityColors[wf.priority]}`}>
                        {wf.priority.toUpperCase()}
                      </span>
                    </div>
                    <p className="text-xs text-gray-500 mt-0.5">
                      Patient {wf.patient_id} · {wf.assigned_to}
                    </p>
                  </div>
                  <span className="text-xs text-gray-500">{wf.started_at}</span>
                </div>

                {/* Progress */}
                <div className="flex items-center gap-3">
                  <div className="flex-1 h-1.5 bg-gray-100 rounded-full overflow-hidden">
                    <div
                      className={`h-full rounded-full transition-all ${
                        wf.status === "completed" ? "bg-green-500" : "bg-blue-500"
                      }`}
                      style={{ width: `${(wf.steps_completed / wf.total_steps) * 100}%` }}
                    />
                  </div>
                  <span className="text-xs text-gray-500 whitespace-nowrap">
                    {wf.steps_completed}/{wf.total_steps} steps
                  </span>
                </div>

                <div className="mt-2 text-xs text-gray-500">
                  Current: <span className="text-gray-900">{wf.current_step}</span>
                </div>
              </div>
            ))}
          </div>

          {/* Tasks */}
          <div className="col-span-5 space-y-4">
            <h2 className="text-lg font-semibold">My Tasks</h2>

            {tasks.map((task) => (
              <div
                key={task.id}
                className={`p-3 bg-white rounded-lg border border-gray-200`}
              >
                <div className="flex items-start gap-2">
                  <div className={`w-2 h-2 rounded-full mt-1.5 ${taskStatusColors[task.status]}`} />
                  <div className="flex-1">
                    <div className="flex items-center gap-2">
                      <h4 className="text-sm font-medium">{task.title}</h4>
                      <span className={`text-[10px] font-semibold ${priorityColors[task.priority]}`}>
                        {task.priority}
                      </span>
                    </div>
                    <p className="text-xs text-gray-500 mt-0.5">{task.description}</p>
                    <div className="flex items-center gap-3 mt-1.5 text-[10px] text-gray-500">
                      <span>{task.patient_id}</span>
                      <span>{task.assigned_to}</span>
                      <span className={task.status === "overdue" ? "text-red-600 font-semibold" : ""}>
                        Due: {task.due_date}
                      </span>
                    </div>
                  </div>
                </div>
              </div>
            ))}
          </div>
        </div>

        <div className="col-span-12 mt-6">
          <AIInsightsPanel
            feature="Workflow Dashboard"
            prompt="Analyze clinical workflow optimization for breast cancer screening programs. Cover: optimal task prioritization for screening coordinators, workflow bottleneck identification, patient scheduling efficiency, quality metrics tracking, and evidence-based recommendations for reducing time-to-diagnosis. Include NCCN workflow guidelines."
            title="AI Workflow Optimization Insights"
          />
        </div>
      </div>
    </div>
  );
}
