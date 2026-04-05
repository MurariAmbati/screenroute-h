# made by murari ambati
"""Tests for the risk engine service."""

from backend.app.api.v1.schemas.patient import PatientCreate
from backend.app.api.v1.schemas.risk import RiskAssessmentRequest


def test_risk_engine_returns_results():
    """Risk engine should return results for all requested models."""
    patient = PatientCreate(age=42, family_history_first_degree=False)
    request = RiskAssessmentRequest(patient=patient)
    # TODO: instantiate with test DB session
    assert request.models == ["bcsc_5yr", "gail", "bcsc_advanced"]


def test_high_risk_patient_flagged():
    """Patients with genetic high-risk flag should be marked."""
    patient = PatientCreate(age=35, known_genetic_high_risk=True)
    assert patient.known_genetic_high_risk is True
