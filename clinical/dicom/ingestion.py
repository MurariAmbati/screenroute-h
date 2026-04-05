# made by murari ambati
"""DICOM ingestion service for mammography studies.

Interfaces with Orthanc PACS to retrieve DICOM studies, extract
relevant metadata, and prepare images for AI inference.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any
from pathlib import Path

import httpx


@dataclass
class DicomStudyMetadata:
    """Extracted metadata from a DICOM mammography study."""
    study_instance_uid: str
    patient_id: str
    patient_name: str
    study_date: str
    modality: str
    institution_name: str
    series: list[DicomSeriesMetadata]


@dataclass
class DicomSeriesMetadata:
    """Metadata from a single DICOM series."""
    series_instance_uid: str
    series_description: str
    modality: str
    body_part: str
    laterality: str  # L or R
    view_position: str  # CC, MLO, etc.
    num_instances: int


class OrthancClient:
    """Client for Orthanc DICOM server REST API."""

    def __init__(
        self,
        base_url: str = "http://localhost:8042",
        username: str | None = None,
        password: str | None = None,
    ):
        self.base_url = base_url.rstrip("/")
        self._auth = (username, password) if username else None

    async def list_studies(self) -> list[str]:
        """List all study IDs in Orthanc."""
        async with httpx.AsyncClient(timeout=30) as client:
            resp = await client.get(
                f"{self.base_url}/studies",
                auth=self._auth,
            )
            resp.raise_for_status()
            return resp.json()

    async def get_study(self, study_id: str) -> dict[str, Any]:
        """Get study metadata from Orthanc."""
        async with httpx.AsyncClient(timeout=30) as client:
            resp = await client.get(
                f"{self.base_url}/studies/{study_id}",
                auth=self._auth,
            )
            resp.raise_for_status()
            return resp.json()

    async def get_series(self, series_id: str) -> dict[str, Any]:
        """Get series metadata."""
        async with httpx.AsyncClient(timeout=30) as client:
            resp = await client.get(
                f"{self.base_url}/series/{series_id}",
                auth=self._auth,
            )
            resp.raise_for_status()
            return resp.json()

    async def get_instance_preview(self, instance_id: str) -> bytes:
        """Get PNG preview of a DICOM instance."""
        async with httpx.AsyncClient(timeout=60) as client:
            resp = await client.get(
                f"{self.base_url}/instances/{instance_id}/preview",
                auth=self._auth,
            )
            resp.raise_for_status()
            return resp.content

    async def get_instance_dicom(self, instance_id: str) -> bytes:
        """Get raw DICOM file for an instance."""
        async with httpx.AsyncClient(timeout=60) as client:
            resp = await client.get(
                f"{self.base_url}/instances/{instance_id}/file",
                auth=self._auth,
            )
            resp.raise_for_status()
            return resp.content

    async def upload_dicom(self, dicom_bytes: bytes) -> dict[str, Any]:
        """Upload a DICOM file to Orthanc."""
        async with httpx.AsyncClient(timeout=120) as client:
            resp = await client.post(
                f"{self.base_url}/instances",
                content=dicom_bytes,
                headers={"Content-Type": "application/dicom"},
                auth=self._auth,
            )
            resp.raise_for_status()
            return resp.json()

    async def query_studies_by_patient(
        self, patient_id: str,
    ) -> list[dict[str, Any]]:
        """Find all studies for a patient using DICOM tag queries."""
        async with httpx.AsyncClient(timeout=30) as client:
            resp = await client.post(
                f"{self.base_url}/tools/find",
                json={
                    "Level": "Study",
                    "Query": {"PatientID": patient_id},
                    "Expand": True,
                },
                auth=self._auth,
            )
            resp.raise_for_status()
            return resp.json()


class DicomProcessor:
    """Process DICOM mammography images for AI inference."""

    MAMMOGRAPHY_VIEWS = ["CC", "MLO", "XCCL", "LM", "ML"]

    def __init__(self, orthanc: OrthancClient):
        self.orthanc = orthanc

    async def extract_study_metadata(
        self, study_id: str,
    ) -> DicomStudyMetadata:
        """Extract structured metadata from a DICOM study."""
        study_data = await self.orthanc.get_study(study_id)
        main_tags = study_data.get("MainDicomTags", {})
        patient_tags = study_data.get("PatientMainDicomTags", {})

        series_list = []
        for series_id in study_data.get("Series", []):
            series_data = await self.orthanc.get_series(series_id)
            s_tags = series_data.get("MainDicomTags", {})
            series_list.append(DicomSeriesMetadata(
                series_instance_uid=s_tags.get("SeriesInstanceUID", ""),
                series_description=s_tags.get("SeriesDescription", ""),
                modality=s_tags.get("Modality", "MG"),
                body_part=s_tags.get("BodyPartExamined", "BREAST"),
                laterality=s_tags.get("Laterality", ""),
                view_position=s_tags.get("ViewPosition", ""),
                num_instances=len(series_data.get("Instances", [])),
            ))

        return DicomStudyMetadata(
            study_instance_uid=main_tags.get("StudyInstanceUID", ""),
            patient_id=patient_tags.get("PatientID", ""),
            patient_name=patient_tags.get("PatientName", ""),
            study_date=main_tags.get("StudyDate", ""),
            modality=main_tags.get("ModalitiesInStudy", "MG"),
            institution_name=main_tags.get("InstitutionName", ""),
            series=series_list,
        )

    def identify_mammogram_views(
        self, metadata: DicomStudyMetadata,
    ) -> dict[str, list[DicomSeriesMetadata]]:
        """Identify standard mammographic views from study series."""
        views: dict[str, list[DicomSeriesMetadata]] = {
            "L_CC": [], "R_CC": [], "L_MLO": [], "R_MLO": [],
        }
        for series in metadata.series:
            lat = series.laterality.upper()
            view = series.view_position.upper()
            key = f"{lat}_{view}" if lat and view else ""
            if key in views:
                views[key].append(series)
        return views
