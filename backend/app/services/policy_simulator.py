# made by murari ambati
"""Policy simulator service — launches Monte Carlo simulation runs."""

import uuid

from sqlalchemy.orm import Session

from backend.app.api.v1.schemas.simulation import SimulationRequest, SimulationResponse
from backend.app.db.models.simulation_run import SimulationRun


class PolicySimulatorService:
    def __init__(self, db: Session):
        self.db = db

    def launch(self, request: SimulationRequest) -> SimulationResponse:
        """Create a simulation run and dispatch to Celery worker."""
        run = SimulationRun(
            id=uuid.uuid4(),
            patient_id=None,  # Will be set after patient creation
            num_trajectories=request.num_trajectories,
            horizon_years=request.horizon_years,
            status="pending",
        )
        # TODO: dispatch to celery worker
        # simulation_worker.run_mc_simulation.delay(str(run.id), request.model_dump())

        return SimulationResponse(
            run_id=run.id,
            status="pending",
            num_trajectories=request.num_trajectories,
            horizon_years=request.horizon_years,
        )

    def get(self, run_id):
        """Get simulation results by run ID."""
        run = self.db.query(SimulationRun).filter(SimulationRun.id == run_id).first()
        if not run:
            return SimulationResponse(
                run_id=run_id, status="not_found", num_trajectories=0, horizon_years=0
            )
        return SimulationResponse(
            run_id=run.id,
            status=run.status,
            num_trajectories=run.num_trajectories,
            horizon_years=run.horizon_years,
            candidate_routes=run.candidate_routes,
            pareto_frontier=run.pareto_frontier,
            value_of_information=run.value_of_information,
        )

    def get_trajectories(self, run_id, limit: int = 100):
        """Get sample trajectories (placeholder)."""
        return {"run_id": str(run_id), "trajectories": [], "count": 0}
