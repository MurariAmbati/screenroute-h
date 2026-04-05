# made by murari ambati
"""Simulation schemas."""

from uuid import UUID

from pydantic import BaseModel

from backend.app.api.v1.schemas.patient import PatientCreate
from backend.app.api.v1.schemas.screening_state import ScreeningHistoryInput


class SimulationRequest(BaseModel):
    patient: PatientCreate
    screening_history: ScreeningHistoryInput | None = None
    num_trajectories: int = 1000
    horizon_years: int = 10
    preferences: dict | None = None


class SimulationResponse(BaseModel):
    run_id: UUID
    status: str  # pending, running, completed, failed
    num_trajectories: int
    horizon_years: int
    candidate_routes: list[dict] | None = None
    pareto_frontier: list[str] | None = None
    value_of_information: dict | None = None
    summary_metrics: dict | None = None
