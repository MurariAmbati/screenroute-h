# made by murari ambati
"""Access context service — route feasibility scoring."""

from sqlalchemy.orm import Session

from backend.app.db.models.population_context import PopulationContext


class AccessContextService:
    def __init__(self, db: Session):
        self.db = db

    def get_feasibility(self, county_fips: str | None, preferences: dict | None) -> dict:
        """Score route feasibility based on access context and preferences."""
        if not county_fips:
            return {"feasibility_score": 0.8, "context": "no county data"}

        county = (
            self.db.query(PopulationContext)
            .filter(PopulationContext.county_fips == county_fips)
            .first()
        )
        if not county:
            return {"feasibility_score": 0.8, "context": f"county {county_fips} not in DB"}

        # Simple feasibility heuristic
        score = 0.5
        if county.mammography_prevalence:
            score += 0.3 * county.mammography_prevalence
        if county.transportation_barrier_pct:
            score -= 0.2 * county.transportation_barrier_pct

        return {
            "feasibility_score": max(0.0, min(1.0, score)),
            "county": county.county_name,
            "mammography_prevalence": county.mammography_prevalence,
        }
