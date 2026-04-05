# made by murari ambati
"""Tests for policy simulator."""


def test_simulation_request_defaults():
    from backend.app.api.v1.schemas.simulation import SimulationRequest
    from backend.app.api.v1.schemas.patient import PatientCreate

    patient = PatientCreate(age=46)
    req = SimulationRequest(patient=patient)
    assert req.num_trajectories == 1000
    assert req.horizon_years == 10
