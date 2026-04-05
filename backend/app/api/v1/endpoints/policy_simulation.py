# made by murari ambati
"""Policy simulation endpoints."""

from uuid import UUID

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from backend.app.api.v1.schemas.simulation import SimulationRequest, SimulationResponse
from backend.app.dependencies import get_db
from backend.app.services.policy_simulator import PolicySimulatorService

router = APIRouter()


@router.post("/run", response_model=SimulationResponse, status_code=202)
def run_simulation(request: SimulationRequest, db: Session = Depends(get_db)):
    """Launch a Monte Carlo policy simulation for a patient.

    Returns immediately with a run ID. Results streamed via WebSocket.
    """
    service = PolicySimulatorService(db)
    return service.launch(request)


@router.get("/{run_id}", response_model=SimulationResponse)
def get_simulation(run_id: UUID, db: Session = Depends(get_db)):
    """Get simulation results by run ID."""
    service = PolicySimulatorService(db)
    return service.get(run_id)


@router.get("/{run_id}/trajectories")
def get_trajectories(run_id: UUID, limit: int = 100, db: Session = Depends(get_db)):
    """Get sample trajectories from a simulation run."""
    service = PolicySimulatorService(db)
    return service.get_trajectories(run_id, limit=limit)
