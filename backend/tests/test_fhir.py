# made by murari ambati
"""Tests for FHIR schemas."""

from backend.app.api.v1.schemas.fhir import FHIRPatientSummary


def test_fhir_patient_summary():
    s = FHIRPatientSummary(fhir_id="test-123")
    assert s.fhir_id == "test-123"
    assert s.observations == []
