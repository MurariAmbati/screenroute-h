# made by murari ambati
"""FHIR-related schemas."""

from pydantic import BaseModel


class FHIRPatientSummary(BaseModel):
    fhir_id: str
    name: str | None = None
    birth_date: str | None = None
    gender: str | None = None
    observations: list[dict] = []
    imaging_studies: list[dict] = []
    diagnostic_reports: list[dict] = []


class FHIRExportResult(BaseModel):
    patient_fhir_id: str
    resources_created: list[dict]
    care_plan_id: str | None = None
