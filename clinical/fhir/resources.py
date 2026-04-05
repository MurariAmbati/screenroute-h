# made by murari ambati
"""FHIR R4 resource definitions for ScreenRoute.

Defines Pydantic models representing FHIR R4 resources used
in breast cancer screening workflows.
"""

from __future__ import annotations

from datetime import date, datetime
from enum import Enum
from typing import Any

from pydantic import BaseModel, Field


class Gender(str, Enum):
    MALE = "male"
    FEMALE = "female"
    OTHER = "other"
    UNKNOWN = "unknown"


class FHIRCoding(BaseModel):
    system: str
    code: str
    display: str | None = None


class FHIRCodeableConcept(BaseModel):
    coding: list[FHIRCoding] = []
    text: str | None = None


class FHIRReference(BaseModel):
    reference: str
    type: str | None = None
    display: str | None = None


class FHIRPeriod(BaseModel):
    start: datetime | None = None
    end: datetime | None = None


class FHIRQuantity(BaseModel):
    value: float
    unit: str | None = None
    system: str | None = None
    code: str | None = None


# --- Patient Resource ---

class PatientName(BaseModel):
    family: str
    given: list[str] = []
    use: str = "official"


class PatientResource(BaseModel):
    """FHIR R4 Patient resource."""
    resourceType: str = "Patient"
    id: str | None = None
    identifier: list[dict[str, Any]] = []
    name: list[PatientName] = []
    gender: Gender = Gender.FEMALE
    birthDate: date | None = None
    active: bool = True

    def age_at(self, reference_date: date | None = None) -> int | None:
        if self.birthDate is None:
            return None
        ref = reference_date or date.today()
        return ref.year - self.birthDate.year - (
            (ref.month, ref.day) < (self.birthDate.month, self.birthDate.day)
        )


# --- Observation Resource ---

class ObservationResource(BaseModel):
    """FHIR R4 Observation resource for screening findings."""
    resourceType: str = "Observation"
    id: str | None = None
    status: str = "final"
    category: list[FHIRCodeableConcept] = []
    code: FHIRCodeableConcept
    subject: FHIRReference
    effectiveDateTime: datetime | None = None
    valueCodeableConcept: FHIRCodeableConcept | None = None
    valueQuantity: FHIRQuantity | None = None
    component: list[dict[str, Any]] = []


# --- DiagnosticReport Resource ---

class DiagnosticReportResource(BaseModel):
    """FHIR R4 DiagnosticReport for mammography/imaging results."""
    resourceType: str = "DiagnosticReport"
    id: str | None = None
    status: str = "final"
    category: list[FHIRCodeableConcept] = []
    code: FHIRCodeableConcept
    subject: FHIRReference
    effectiveDateTime: datetime | None = None
    conclusion: str | None = None
    conclusionCode: list[FHIRCodeableConcept] = []
    result: list[FHIRReference] = []


# --- RiskAssessment Resource ---

class RiskAssessmentPrediction(BaseModel):
    outcome: FHIRCodeableConcept
    probabilityDecimal: float | None = None
    whenPeriod: FHIRPeriod | None = None
    rationale: str | None = None


class RiskAssessmentResource(BaseModel):
    """FHIR R4 RiskAssessment for breast cancer risk."""
    resourceType: str = "RiskAssessment"
    id: str | None = None
    status: str = "final"
    subject: FHIRReference
    occurrenceDateTime: datetime | None = None
    method: FHIRCodeableConcept | None = None
    prediction: list[RiskAssessmentPrediction] = []
    basis: list[FHIRReference] = []
    note: list[dict[str, str]] = []


# --- ImagingStudy Resource ---

class ImagingStudySeries(BaseModel):
    uid: str
    modality: FHIRCoding
    bodySite: FHIRCoding | None = None
    numberOfInstances: int = 0


class ImagingStudyResource(BaseModel):
    """FHIR R4 ImagingStudy for mammography DICOM studies."""
    resourceType: str = "ImagingStudy"
    id: str | None = None
    status: str = "available"
    subject: FHIRReference
    started: datetime | None = None
    modality: list[FHIRCoding] = []
    numberOfSeries: int = 0
    numberOfInstances: int = 0
    series: list[ImagingStudySeries] = []
    endpoint: list[FHIRReference] = []


# --- ServiceRequest Resource ---

class ServiceRequestResource(BaseModel):
    """FHIR R4 ServiceRequest for screening orders."""
    resourceType: str = "ServiceRequest"
    id: str | None = None
    status: str = "active"
    intent: str = "order"
    category: list[FHIRCodeableConcept] = []
    code: FHIRCodeableConcept
    subject: FHIRReference
    occurrencePeriod: FHIRPeriod | None = None
    reasonCode: list[FHIRCodeableConcept] = []
    note: list[dict[str, str]] = []


# --- CarePlan Resource ---

class CarePlanActivity(BaseModel):
    detail: dict[str, Any] = {}


class CarePlanResource(BaseModel):
    """FHIR R4 CarePlan for screening schedules."""
    resourceType: str = "CarePlan"
    id: str | None = None
    status: str = "active"
    intent: str = "plan"
    category: list[FHIRCodeableConcept] = []
    subject: FHIRReference
    period: FHIRPeriod | None = None
    activity: list[CarePlanActivity] = []
