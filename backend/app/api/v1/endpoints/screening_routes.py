# made by murari ambati
"""Screening route comparison endpoints."""

from uuid import UUID

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from backend.app.api.v1.schemas.route import RouteComparisonRequest, RouteComparisonResponse
from backend.app.dependencies import get_db
from backend.app.services.route_comparator import RouteComparatorService

router = APIRouter()


@router.post("/compare", response_model=RouteComparisonResponse)
def compare_routes(request: RouteComparisonRequest, db: Session = Depends(get_db)):
    """Compare candidate screening routes for a patient profile.

    Returns the benefit-harm frontier with guideline alignment annotations.
    """
    service = RouteComparatorService(db)
    return service.compare(request)


@router.get("/{patient_id}/frontier")
def get_frontier(patient_id: UUID, db: Session = Depends(get_db)):
    """Get the screening route frontier for an existing patient."""
    service = RouteComparatorService(db)
    return service.get_frontier(patient_id)
