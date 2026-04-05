# made by murari ambati
"""SMART on FHIR scopes and permission management."""

from __future__ import annotations

from dataclasses import dataclass
from enum import Enum


class FHIRScope(str, Enum):
    """Standard SMART scopes used by ScreenRoute."""
    PATIENT_READ = "patient/Patient.read"
    OBSERVATION_READ = "patient/Observation.read"
    OBSERVATION_WRITE = "patient/Observation.write"
    DIAGNOSTIC_REPORT_READ = "patient/DiagnosticReport.read"
    RISK_ASSESSMENT_READ = "patient/RiskAssessment.read"
    RISK_ASSESSMENT_WRITE = "patient/RiskAssessment.write"
    CARE_PLAN_READ = "patient/CarePlan.read"
    CARE_PLAN_WRITE = "patient/CarePlan.write"
    IMAGING_STUDY_READ = "patient/ImagingStudy.read"
    SERVICE_REQUEST_WRITE = "patient/ServiceRequest.write"
    LAUNCH = "launch"
    OPENID = "openid"
    FHIR_USER = "fhirUser"


@dataclass
class ScopeSet:
    """A named set of SMART scopes for a use case."""
    name: str
    scopes: list[FHIRScope]
    description: str


# Pre-defined scope sets
INDIVIDUAL_VIEWER = ScopeSet(
    name="individual_viewer",
    scopes=[
        FHIRScope.PATIENT_READ,
        FHIRScope.OBSERVATION_READ,
        FHIRScope.DIAGNOSTIC_REPORT_READ,
        FHIRScope.RISK_ASSESSMENT_READ,
        FHIRScope.CARE_PLAN_READ,
        FHIRScope.IMAGING_STUDY_READ,
        FHIRScope.LAUNCH,
        FHIRScope.OPENID,
    ],
    description="Read-only access for individual/patient portal use",
)

CLINICIAN_FULL = ScopeSet(
    name="clinician_full",
    scopes=[
        FHIRScope.PATIENT_READ,
        FHIRScope.OBSERVATION_READ,
        FHIRScope.OBSERVATION_WRITE,
        FHIRScope.DIAGNOSTIC_REPORT_READ,
        FHIRScope.RISK_ASSESSMENT_READ,
        FHIRScope.RISK_ASSESSMENT_WRITE,
        FHIRScope.CARE_PLAN_READ,
        FHIRScope.CARE_PLAN_WRITE,
        FHIRScope.IMAGING_STUDY_READ,
        FHIRScope.SERVICE_REQUEST_WRITE,
        FHIRScope.LAUNCH,
        FHIRScope.OPENID,
        FHIRScope.FHIR_USER,
    ],
    description="Full read/write access for clinician dashboard",
)


def validate_scopes(granted: list[str], required: ScopeSet) -> list[str]:
    """Check which required scopes are missing from granted."""
    return [s.value for s in required.scopes if s.value not in granted]
