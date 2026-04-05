# made by murari ambati
"""Clinical Workflow Orchestration Engine.

State-machine based workflow engine for managing complex clinical workflows:
screening pathways, follow-up protocols, multidisciplinary team reviews,
and care coordination.
"""

from __future__ import annotations

import uuid
from dataclasses import dataclass, field
from datetime import datetime, timedelta
from enum import Enum
from typing import Any, Callable


class WorkflowStatus(str, Enum):
    PENDING = "pending"
    ACTIVE = "active"
    PAUSED = "paused"
    COMPLETED = "completed"
    FAILED = "failed"
    CANCELLED = "cancelled"
    TIMED_OUT = "timed_out"


class StepType(str, Enum):
    TASK = "task"  # Human task
    SERVICE = "service"  # Automated service call
    DECISION = "decision"  # XOR gateway
    PARALLEL = "parallel"  # AND gateway (fork)
    JOIN = "join"  # AND gateway (join)
    TIMER = "timer"  # Wait for duration
    EVENT = "event"  # Wait for event


@dataclass
class WorkflowStep:
    id: str
    name: str
    step_type: StepType
    description: str = ""
    assignee_role: str | None = None  # for TASK type
    timeout_hours: float | None = None
    transitions: dict[str, str] = field(default_factory=dict)  # outcome -> next_step_id
    metadata: dict[str, Any] = field(default_factory=dict)


@dataclass
class WorkflowDefinition:
    id: str
    name: str
    version: str
    steps: dict[str, WorkflowStep]
    start_step_id: str
    description: str = ""

    def validate(self) -> list[str]:
        """Validate workflow definition for structural issues."""
        errors = []
        if self.start_step_id not in self.steps:
            errors.append(f"Start step '{self.start_step_id}' not found in steps")

        for step_id, step in self.steps.items():
            for outcome, target_id in step.transitions.items():
                if target_id not in self.steps and target_id != "END":
                    errors.append(
                        f"Step '{step_id}' transition '{outcome}' -> '{target_id}' not found"
                    )
        return errors


@dataclass
class StepExecution:
    step_id: str
    status: WorkflowStatus
    started_at: datetime | None = None
    completed_at: datetime | None = None
    outcome: str | None = None
    result_data: dict[str, Any] = field(default_factory=dict)
    assigned_to: str | None = None
    notes: str = ""


@dataclass
class WorkflowInstance:
    id: str
    definition_id: str
    patient_id: str
    status: WorkflowStatus
    current_step_id: str
    context: dict[str, Any] = field(default_factory=dict)
    step_history: list[StepExecution] = field(default_factory=list)
    created_at: datetime = field(default_factory=datetime.now)
    updated_at: datetime = field(default_factory=datetime.now)
    completed_at: datetime | None = None


# === Predefined Clinical Workflows ===

def create_screening_followup_workflow() -> WorkflowDefinition:
    """Standard screening follow-up workflow for abnormal findings."""
    steps = {
        "initial_review": WorkflowStep(
            id="initial_review",
            name="Radiologist Initial Review",
            step_type=StepType.TASK,
            assignee_role="radiologist",
            timeout_hours=48,
            transitions={
                "bi_rads_1_2": "normal_result",
                "bi_rads_0": "additional_imaging",
                "bi_rads_3": "short_interval_followup",
                "bi_rads_4_5": "biopsy_recommendation",
            },
        ),
        "normal_result": WorkflowStep(
            id="normal_result",
            name="Send Normal Result",
            step_type=StepType.SERVICE,
            transitions={"done": "schedule_routine"},
        ),
        "schedule_routine": WorkflowStep(
            id="schedule_routine",
            name="Schedule Routine Screening",
            step_type=StepType.SERVICE,
            transitions={"done": "END"},
        ),
        "additional_imaging": WorkflowStep(
            id="additional_imaging",
            name="Schedule Additional Imaging",
            step_type=StepType.TASK,
            assignee_role="scheduler",
            timeout_hours=72,
            transitions={
                "imaging_scheduled": "await_additional_imaging",
                "patient_declined": "patient_decision",
            },
        ),
        "await_additional_imaging": WorkflowStep(
            id="await_additional_imaging",
            name="Wait for Additional Imaging",
            step_type=StepType.EVENT,
            timeout_hours=336,  # 14 days
            transitions={
                "imaging_completed": "diagnostic_review",
                "timeout": "escalate_coordinator",
            },
        ),
        "diagnostic_review": WorkflowStep(
            id="diagnostic_review",
            name="Diagnostic Imaging Review",
            step_type=StepType.TASK,
            assignee_role="radiologist",
            timeout_hours=48,
            transitions={
                "benign": "normal_result",
                "probably_benign": "short_interval_followup",
                "suspicious": "biopsy_recommendation",
            },
        ),
        "short_interval_followup": WorkflowStep(
            id="short_interval_followup",
            name="Schedule 6-Month Follow-up",
            step_type=StepType.SERVICE,
            transitions={"done": "await_followup"},
        ),
        "await_followup": WorkflowStep(
            id="await_followup",
            name="Wait for 6-Month Follow-up",
            step_type=StepType.TIMER,
            timeout_hours=4320,  # ~6 months
            transitions={"timer_complete": "followup_imaging"},
        ),
        "followup_imaging": WorkflowStep(
            id="followup_imaging",
            name="Follow-up Imaging",
            step_type=StepType.TASK,
            assignee_role="radiologist",
            transitions={
                "stable": "continued_surveillance",
                "changed": "biopsy_recommendation",
                "resolved": "normal_result",
            },
        ),
        "continued_surveillance": WorkflowStep(
            id="continued_surveillance",
            name="Continue Surveillance Protocol",
            step_type=StepType.DECISION,
            transitions={
                "24_months_stable": "schedule_routine",
                "not_yet": "await_followup",
            },
        ),
        "biopsy_recommendation": WorkflowStep(
            id="biopsy_recommendation",
            name="Recommend Biopsy",
            step_type=StepType.PARALLEL,
            transitions={
                "fork": "notify_patient_biopsy",
            },
            metadata={"parallel_steps": ["notify_patient_biopsy", "schedule_biopsy", "notify_pcp"]},
        ),
        "notify_patient_biopsy": WorkflowStep(
            id="notify_patient_biopsy",
            name="Notify Patient of Biopsy Recommendation",
            step_type=StepType.SERVICE,
            transitions={"done": "join_biopsy"},
        ),
        "schedule_biopsy": WorkflowStep(
            id="schedule_biopsy",
            name="Schedule Biopsy",
            step_type=StepType.TASK,
            assignee_role="scheduler",
            timeout_hours=120,
            transitions={"done": "join_biopsy"},
        ),
        "notify_pcp": WorkflowStep(
            id="notify_pcp",
            name="Notify Primary Care Provider",
            step_type=StepType.SERVICE,
            transitions={"done": "join_biopsy"},
        ),
        "join_biopsy": WorkflowStep(
            id="join_biopsy",
            name="Biopsy Preparation Complete",
            step_type=StepType.JOIN,
            transitions={"all_complete": "await_biopsy_result"},
        ),
        "await_biopsy_result": WorkflowStep(
            id="await_biopsy_result",
            name="Await Biopsy Result",
            step_type=StepType.EVENT,
            timeout_hours=168,
            transitions={
                "benign": "benign_result",
                "malignant": "cancer_pathway",
                "atypical": "mdt_review",
            },
        ),
        "benign_result": WorkflowStep(
            id="benign_result",
            name="Communicate Benign Result",
            step_type=StepType.SERVICE,
            transitions={"done": "risk_reassessment"},
        ),
        "risk_reassessment": WorkflowStep(
            id="risk_reassessment",
            name="Risk Reassessment Post-Biopsy",
            step_type=StepType.SERVICE,
            transitions={"done": "schedule_routine"},
        ),
        "cancer_pathway": WorkflowStep(
            id="cancer_pathway",
            name="Initiate Cancer Care Pathway",
            step_type=StepType.SERVICE,
            transitions={"done": "mdt_review"},
        ),
        "mdt_review": WorkflowStep(
            id="mdt_review",
            name="Multidisciplinary Team Review",
            step_type=StepType.TASK,
            assignee_role="mdt_coordinator",
            timeout_hours=168,
            transitions={"reviewed": "END"},
        ),
        "patient_decision": WorkflowStep(
            id="patient_decision",
            name="Document Patient Decision",
            step_type=StepType.TASK,
            assignee_role="navigator",
            transitions={"documented": "END"},
        ),
        "escalate_coordinator": WorkflowStep(
            id="escalate_coordinator",
            name="Escalate to Care Coordinator",
            step_type=StepType.TASK,
            assignee_role="care_coordinator",
            timeout_hours=48,
            transitions={"resolved": "additional_imaging"},
        ),
    }

    return WorkflowDefinition(
        id="screening_followup_v1",
        name="Screening Follow-up Workflow",
        version="1.0",
        steps=steps,
        start_step_id="initial_review",
        description="Standard workflow for managing abnormal screening findings through diagnosis.",
    )


def create_high_risk_pathway_workflow() -> WorkflowDefinition:
    """High-risk patient management pathway."""
    steps = {
        "risk_assessment": WorkflowStep(
            id="risk_assessment",
            name="Comprehensive Risk Assessment",
            step_type=StepType.SERVICE,
            transitions={"assessed": "risk_stratification"},
        ),
        "risk_stratification": WorkflowStep(
            id="risk_stratification",
            name="Risk Stratification Decision",
            step_type=StepType.DECISION,
            transitions={
                "very_high": "genetic_counseling",
                "high": "enhanced_screening",
                "intermediate": "shared_decision",
                "average_low": "routine_screening",
            },
        ),
        "genetic_counseling": WorkflowStep(
            id="genetic_counseling",
            name="Refer to Genetic Counseling",
            step_type=StepType.TASK,
            assignee_role="genetic_counselor",
            timeout_hours=336,
            transitions={
                "testing_done": "genetic_results_review",
                "declined": "enhanced_screening",
            },
        ),
        "genetic_results_review": WorkflowStep(
            id="genetic_results_review",
            name="Review Genetic Testing Results",
            step_type=StepType.TASK,
            assignee_role="genetic_counselor",
            transitions={
                "pathogenic": "high_risk_clinic",
                "vus": "enhanced_screening",
                "negative": "enhanced_screening",
            },
        ),
        "high_risk_clinic": WorkflowStep(
            id="high_risk_clinic",
            name="High-Risk Breast Clinic Referral",
            step_type=StepType.TASK,
            assignee_role="breast_specialist",
            transitions={
                "plan_created": "enhanced_screening",
            },
        ),
        "enhanced_screening": WorkflowStep(
            id="enhanced_screening",
            name="Set Up Enhanced Screening Protocol",
            step_type=StepType.SERVICE,
            transitions={"done": "chemoprevention_assessment"},
        ),
        "chemoprevention_assessment": WorkflowStep(
            id="chemoprevention_assessment",
            name="Assess Chemoprevention Options",
            step_type=StepType.TASK,
            assignee_role="breast_specialist",
            transitions={
                "recommended": "shared_decision",
                "not_applicable": "END",
            },
        ),
        "shared_decision": WorkflowStep(
            id="shared_decision",
            name="Shared Decision-Making Consultation",
            step_type=StepType.TASK,
            assignee_role="provider",
            transitions={"decided": "END"},
        ),
        "routine_screening": WorkflowStep(
            id="routine_screening",
            name="Schedule Routine Screening",
            step_type=StepType.SERVICE,
            transitions={"done": "END"},
        ),
    }

    return WorkflowDefinition(
        id="high_risk_pathway_v1",
        name="High-Risk Patient Management Pathway",
        version="1.0",
        steps=steps,
        start_step_id="risk_assessment",
    )


class WorkflowEngine:
    """Execute and manage workflow instances."""

    def __init__(self):
        self.definitions: dict[str, WorkflowDefinition] = {}
        self.instances: dict[str, WorkflowInstance] = {}
        self.event_handlers: dict[str, list[Callable]] = {}

    def register_definition(self, definition: WorkflowDefinition) -> None:
        errors = definition.validate()
        if errors:
            raise ValueError(f"Invalid workflow: {errors}")
        self.definitions[definition.id] = definition

    def start_workflow(
        self, definition_id: str, patient_id: str, context: dict[str, Any] | None = None
    ) -> WorkflowInstance:
        defn = self.definitions.get(definition_id)
        if not defn:
            raise ValueError(f"Workflow definition '{definition_id}' not found")

        instance = WorkflowInstance(
            id=str(uuid.uuid4()),
            definition_id=definition_id,
            patient_id=patient_id,
            status=WorkflowStatus.ACTIVE,
            current_step_id=defn.start_step_id,
            context=context or {},
        )
        self.instances[instance.id] = instance
        return instance

    def complete_step(
        self,
        instance_id: str,
        outcome: str,
        result_data: dict[str, Any] | None = None,
        notes: str = "",
    ) -> WorkflowInstance:
        instance = self.instances.get(instance_id)
        if not instance:
            raise ValueError(f"Workflow instance '{instance_id}' not found")
        if instance.status != WorkflowStatus.ACTIVE:
            raise ValueError(f"Workflow is {instance.status.value}, cannot complete step")

        defn = self.definitions[instance.definition_id]
        step = defn.steps[instance.current_step_id]

        # Record step execution
        execution = StepExecution(
            step_id=instance.current_step_id,
            status=WorkflowStatus.COMPLETED,
            started_at=instance.updated_at,
            completed_at=datetime.now(),
            outcome=outcome,
            result_data=result_data or {},
            notes=notes,
        )
        instance.step_history.append(execution)

        # Determine next step
        next_step_id = step.transitions.get(outcome)
        if next_step_id is None:
            raise ValueError(
                f"No transition for outcome '{outcome}' in step '{step.id}'"
            )

        if next_step_id == "END":
            instance.status = WorkflowStatus.COMPLETED
            instance.completed_at = datetime.now()
        else:
            instance.current_step_id = next_step_id

        instance.updated_at = datetime.now()
        return instance

    def get_pending_tasks(
        self, assignee_role: str | None = None
    ) -> list[dict[str, Any]]:
        """Get all pending tasks, optionally filtered by role."""
        tasks = []
        for instance in self.instances.values():
            if instance.status != WorkflowStatus.ACTIVE:
                continue
            defn = self.definitions.get(instance.definition_id)
            if not defn:
                continue
            step = defn.steps.get(instance.current_step_id)
            if not step or step.step_type != StepType.TASK:
                continue
            if assignee_role and step.assignee_role != assignee_role:
                continue

            tasks.append({
                "workflow_instance_id": instance.id,
                "workflow_name": defn.name,
                "step_id": step.id,
                "step_name": step.name,
                "patient_id": instance.patient_id,
                "assignee_role": step.assignee_role,
                "created_at": instance.updated_at.isoformat(),
                "context": instance.context,
            })
        return tasks
