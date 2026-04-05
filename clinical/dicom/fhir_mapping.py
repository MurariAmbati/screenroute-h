# made by murari ambati
"""DICOM-to-FHIR mapping for ImagingStudy resources."""

from __future__ import annotations

from datetime import datetime
from typing import Any

from ..fhir.resources import (
    ImagingStudyResource, ImagingStudySeries,
    FHIRCoding, FHIRReference,
)
from .ingestion import DicomStudyMetadata


class DicomToFHIRMapper:
    """Map DICOM study metadata to FHIR ImagingStudy resources."""

    MODALITY_MAP = {
        "MG": FHIRCoding(system="http://dicom.nema.org/resources/ontology/DCM", code="MG", display="Mammography"),
        "MR": FHIRCoding(system="http://dicom.nema.org/resources/ontology/DCM", code="MR", display="MRI"),
        "US": FHIRCoding(system="http://dicom.nema.org/resources/ontology/DCM", code="US", display="Ultrasound"),
    }

    BODY_SITE_MAP = {
        "BREAST": FHIRCoding(system="http://snomed.info/sct", code="76752008", display="Breast"),
    }

    @staticmethod
    def to_imaging_study(
        metadata: DicomStudyMetadata,
        patient_ref: str,
    ) -> ImagingStudyResource:
        """Convert DICOM metadata to FHIR ImagingStudy."""
        series = []
        total_instances = 0

        for s in metadata.series:
            modality = DicomToFHIRMapper.MODALITY_MAP.get(
                s.modality,
                FHIRCoding(system="http://dicom.nema.org/resources/ontology/DCM", code=s.modality, display=s.modality),
            )
            body_site = DicomToFHIRMapper.BODY_SITE_MAP.get(
                s.body_part.upper(),
                FHIRCoding(system="http://snomed.info/sct", code="unknown", display=s.body_part),
            )

            series.append(ImagingStudySeries(
                uid=s.series_instance_uid,
                modality=modality,
                bodySite=body_site,
                numberOfInstances=s.num_instances,
            ))
            total_instances += s.num_instances

        # Parse study date
        started = None
        if metadata.study_date:
            try:
                started = datetime.strptime(metadata.study_date, "%Y%m%d")
            except ValueError:
                pass

        return ImagingStudyResource(
            subject=FHIRReference(reference=f"Patient/{patient_ref}"),
            started=started,
            modality=[DicomToFHIRMapper.MODALITY_MAP.get("MG", FHIRCoding(system="", code="MG"))],
            numberOfSeries=len(series),
            numberOfInstances=total_instances,
            series=series,
        )
