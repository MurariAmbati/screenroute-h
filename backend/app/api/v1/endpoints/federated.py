# made by murari ambati
"""Federated learning simulation endpoints."""

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from backend.app.dependencies import get_db
from backend.app.services.federated_service import FederatedService

router = APIRouter()


@router.post("/simulate")
def simulate_federated(num_sites: int = 5, rounds: int = 10, db: Session = Depends(get_db)):
    """Run a federated learning simulation across virtual hospital sites."""
    service = FederatedService(db)
    return service.simulate(num_sites=num_sites, rounds=rounds)


@router.get("/status/{run_id}")
def get_federated_status(run_id: str, db: Session = Depends(get_db)):
    """Get status of a federated learning simulation run."""
    service = FederatedService(db)
    return service.get_status(run_id)


@router.get("/drift/{run_id}")
def get_site_drift(run_id: str, db: Session = Depends(get_db)):
    """Get cross-site distribution drift metrics."""
    service = FederatedService(db)
    return service.get_drift(run_id)
