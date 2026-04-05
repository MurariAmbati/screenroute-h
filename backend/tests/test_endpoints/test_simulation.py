# made by murari ambati
"""Tests for simulation endpoints."""


def test_simulation_schemas_importable():
    from backend.app.api.v1.schemas.simulation import SimulationRequest, SimulationResponse
    assert SimulationRequest is not None
    assert SimulationResponse is not None
