# made by murari ambati
"""Population service — county/community-level context queries."""

from sqlalchemy.orm import Session

from backend.app.db.models.population_context import PopulationContext


class PopulationService:
    def __init__(self, db: Session):
        self.db = db

    def list_counties(self, state: str | None = None, limit: int = 100) -> list[dict]:
        query = self.db.query(PopulationContext)
        if state:
            query = query.filter(PopulationContext.state_name == state)
        counties = query.limit(limit).all()
        return [
            {
                "county_fips": c.county_fips,
                "county_name": c.county_name,
                "state_name": c.state_name,
                "mammography_prevalence": c.mammography_prevalence,
                "social_needs_index": c.social_needs_index,
            }
            for c in counties
        ]

    def get_county(self, fips: str) -> dict:
        county = (
            self.db.query(PopulationContext)
            .filter(PopulationContext.county_fips == fips)
            .first()
        )
        if not county:
            return {"error": f"County {fips} not found"}
        return {
            "county_fips": county.county_fips,
            "county_name": county.county_name,
            "mammography_prevalence": county.mammography_prevalence,
            "transportation_barrier_pct": county.transportation_barrier_pct,
            "food_insecurity_pct": county.food_insecurity_pct,
            "social_needs_index": county.social_needs_index,
        }

    def route_impact(self, age_group: str, density: str) -> list[dict]:
        """Show how routes shift across population strata (placeholder)."""
        return []
