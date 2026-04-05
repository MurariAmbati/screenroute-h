# made by murari ambati
"""Simulation worker — async Monte Carlo policy rollouts."""

from backend.app.workers.celery_app import celery_app


@celery_app.task(bind=True, name="simulation.run_mc")
def run_mc_simulation(self, run_id: str, config: dict):
    """Run Monte Carlo simulation for a patient's screening routes.

    This is dispatched asynchronously and streams progress via WebSocket.
    """
    self.update_state(state="RUNNING", meta={"progress": 0})

    num_trajectories = config.get("num_trajectories", 1000)
    # TODO: import simulation.engine.monte_carlo and run

    self.update_state(state="RUNNING", meta={"progress": 100})

    return {
        "run_id": run_id,
        "status": "completed",
        "num_trajectories": num_trajectories,
    }
