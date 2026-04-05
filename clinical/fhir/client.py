# made by murari ambati
"""FHIR R4 client for communicating with HAPI FHIR server."""

from __future__ import annotations

from typing import Any

import httpx
from pydantic import BaseModel

from .resources import (
    PatientResource,
    RiskAssessmentResource,
    DiagnosticReportResource,
    ImagingStudyResource,
    ObservationResource,
)


class FHIRClientConfig(BaseModel):
    base_url: str = "http://localhost:8080/fhir"
    timeout: float = 30.0
    auth_token: str | None = None


class FHIRClient:
    """Async FHIR R4 REST client."""

    def __init__(self, config: FHIRClientConfig | None = None):
        self.config = config or FHIRClientConfig()
        self._headers = {
            "Content-Type": "application/fhir+json",
            "Accept": "application/fhir+json",
        }
        if self.config.auth_token:
            self._headers["Authorization"] = f"Bearer {self.config.auth_token}"

    async def _request(
        self,
        method: str,
        path: str,
        json_data: dict | None = None,
        params: dict | None = None,
    ) -> dict[str, Any]:
        async with httpx.AsyncClient(
            base_url=self.config.base_url,
            timeout=self.config.timeout,
        ) as client:
            response = await client.request(
                method=method,
                url=path,
                json=json_data,
                params=params,
                headers=self._headers,
            )
            response.raise_for_status()
            return response.json()

    # --- Patient ---

    async def get_patient(self, patient_id: str) -> PatientResource:
        data = await self._request("GET", f"/Patient/{patient_id}")
        return PatientResource(**data)

    async def create_patient(self, patient: PatientResource) -> PatientResource:
        data = await self._request("POST", "/Patient", json_data=patient.model_dump(exclude_none=True))
        return PatientResource(**data)

    async def search_patients(self, **params: str) -> list[PatientResource]:
        data = await self._request("GET", "/Patient", params=params)
        entries = data.get("entry", [])
        return [PatientResource(**e["resource"]) for e in entries]

    # --- RiskAssessment ---

    async def create_risk_assessment(
        self, assessment: RiskAssessmentResource,
    ) -> RiskAssessmentResource:
        data = await self._request(
            "POST", "/RiskAssessment",
            json_data=assessment.model_dump(exclude_none=True),
        )
        return RiskAssessmentResource(**data)

    async def get_risk_assessments(
        self, patient_id: str,
    ) -> list[RiskAssessmentResource]:
        data = await self._request(
            "GET", "/RiskAssessment",
            params={"subject": f"Patient/{patient_id}"},
        )
        entries = data.get("entry", [])
        return [RiskAssessmentResource(**e["resource"]) for e in entries]

    # --- DiagnosticReport ---

    async def create_diagnostic_report(
        self, report: DiagnosticReportResource,
    ) -> DiagnosticReportResource:
        data = await self._request(
            "POST", "/DiagnosticReport",
            json_data=report.model_dump(exclude_none=True),
        )
        return DiagnosticReportResource(**data)

    async def get_diagnostic_reports(
        self, patient_id: str,
    ) -> list[DiagnosticReportResource]:
        data = await self._request(
            "GET", "/DiagnosticReport",
            params={"subject": f"Patient/{patient_id}"},
        )
        entries = data.get("entry", [])
        return [DiagnosticReportResource(**e["resource"]) for e in entries]

    # --- ImagingStudy ---

    async def get_imaging_studies(
        self, patient_id: str,
    ) -> list[ImagingStudyResource]:
        data = await self._request(
            "GET", "/ImagingStudy",
            params={"subject": f"Patient/{patient_id}"},
        )
        entries = data.get("entry", [])
        return [ImagingStudyResource(**e["resource"]) for e in entries]

    # --- Observation ---

    async def create_observation(
        self, observation: ObservationResource,
    ) -> ObservationResource:
        data = await self._request(
            "POST", "/Observation",
            json_data=observation.model_dump(exclude_none=True),
        )
        return ObservationResource(**data)

    # --- Bundle search ---

    async def search(
        self,
        resource_type: str,
        **params: str,
    ) -> list[dict[str, Any]]:
        data = await self._request("GET", f"/{resource_type}", params=params)
        entries = data.get("entry", [])
        return [e["resource"] for e in entries]
