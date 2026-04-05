# made by murari ambati
"""Population explorer endpoints."""

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from backend.app.dependencies import get_db
from backend.app.services.population_service import PopulationService

router = APIRouter()


@router.get("/counties")
def list_counties(
    state: str | None = None,
    limit: int = 100,
    db: Session = Depends(get_db),
):
    """List counties with screening prevalence and access context."""
    service = PopulationService(db)
    return service.list_counties(state=state, limit=limit)


@router.get("/county/{fips}")
def get_county(fips: str, db: Session = Depends(get_db)):
    """Get community context for a specific county."""
    service = PopulationService(db)
    return service.get_county(fips)


@router.get("/route-impact")
def route_impact_by_context(
    age_group: str = Query(default="40-49"),
    density: str = Query(default="c"),
    db: Session = Depends(get_db),
):
    """Show how route recommendations shift across population strata."""
    service = PopulationService(db)
    return service.route_impact(age_group=age_group, density=density)
