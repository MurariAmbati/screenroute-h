# made by murari ambati
"""CDS Hooks service definitions for ScreenRoute.

Implements the HL7 CDS Hooks specification (v2.0) to provide
breast cancer screening decision support within EHR workflows.

Hooks supported:
- patient-view: Show screening status when provider opens patient chart
- order-select: Suggest screening when lab/imaging orders are placed
"""

from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum
from typing import Any


class HookType(str, Enum):
    PATIENT_VIEW = "patient-view"
    ORDER_SELECT = "order-select"
    ORDER_SIGN = "order-sign"
    ENCOUNTER_START = "encounter-start"


class CardIndicator(str, Enum):
    INFO = "info"
    WARNING = "warning"
    CRITICAL = "critical"


@dataclass
class CDSLink:
    """Link to launch ScreenRoute from within the CDS card."""
    label: str
    url: str
    type: str = "smart"  # "smart" | "absolute"
    appContext: str = ""


@dataclass
class CDSSuggestion:
    """A suggested action for the clinician."""
    label: str
    uuid: str | None = None
    isRecommended: bool = False
    actions: list[dict[str, Any]] = field(default_factory=list)


@dataclass
class CDSCard:
    """HL7 CDS Hooks Card response."""
    uuid: str | None = None
    summary: str = ""
    detail: str = ""
    indicator: CardIndicator = CardIndicator.INFO
    source: dict[str, str] = field(default_factory=lambda: {
        "label": "ScreenRoute",
        "url": "https://screenroute.dev",
        "icon": "https://screenroute.dev/icon.png",
    })
    suggestions: list[CDSSuggestion] = field(default_factory=list)
    links: list[CDSLink] = field(default_factory=list)
    selectionBehavior: str = "at-most-one"
    overrideReasons: list[dict[str, str]] = field(default_factory=list)


@dataclass
class CDSHookDefinition:
    """Definition of a CDS Hook endpoint."""
    hook: HookType
    title: str
    description: str
    id: str
    prefetch: dict[str, str] = field(default_factory=dict)

    def to_discovery_dict(self) -> dict[str, Any]:
        return {
            "hook": self.hook.value,
            "title": self.title,
            "description": self.description,
            "id": self.id,
            "prefetch": self.prefetch,
        }


# --- ScreenRoute CDS Hook Definitions ---

SCREENING_DUE_HOOK = CDSHookDefinition(
    hook=HookType.PATIENT_VIEW,
    title="Breast Cancer Screening Status",
    description="Evaluates patient's screening history and risk profile to recommend personalized screening schedule",
    id="screenroute-screening-due",
    prefetch={
        "patient": "Patient/{{context.patientId}}",
        "conditions": "Condition?patient={{context.patientId}}&category=encounter-diagnosis",
        "observations": "Observation?patient={{context.patientId}}&category=imaging&_sort=-date&_count=10",
        "diagnosticReports": "DiagnosticReport?patient={{context.patientId}}&category=imaging&_sort=-date&_count=10",
        "riskAssessments": "RiskAssessment?patient={{context.patientId}}&_sort=-date&_count=5",
    },
)

SCREENING_ORDER_HOOK = CDSHookDefinition(
    hook=HookType.ORDER_SELECT,
    title="Screening Order Optimization",
    description="Suggests optimal screening modality and interval based on patient risk profile",
    id="screenroute-order-select",
    prefetch={
        "patient": "Patient/{{context.patientId}}",
        "riskAssessments": "RiskAssessment?patient={{context.patientId}}&_sort=-date&_count=5",
    },
)

ALL_HOOKS = [SCREENING_DUE_HOOK, SCREENING_ORDER_HOOK]
