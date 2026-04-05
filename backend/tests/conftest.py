# made by murari ambati
"""Pytest fixtures for backend tests."""

import pytest
from fastapi.testclient import TestClient

from backend.app.main import app


@pytest.fixture
def client():
    """FastAPI test client."""
    return TestClient(app)


@pytest.fixture
def sample_patient():
    """Sample patient data for testing."""
    return {
        "age": 42,
        "race_ethnicity": "white",
        "menopausal_status": "premenopausal",
        "bmi": 25.0,
        "age_at_first_birth": 28,
        "age_at_menarche": 12,
        "hormone_therapy": False,
        "family_history_first_degree": False,
        "num_first_degree_relatives": 0,
        "biopsy_history": "none",
        "num_prior_biopsies": 0,
        "known_genetic_high_risk": False,
        "chest_radiation_history": False,
        "county_fips": "25017",
    }


@pytest.fixture
def high_risk_patient():
    """High-risk patient for testing."""
    return {
        "age": 35,
        "family_history_first_degree": True,
        "num_first_degree_relatives": 2,
        "known_genetic_high_risk": True,
        "chest_radiation_history": False,
    }
