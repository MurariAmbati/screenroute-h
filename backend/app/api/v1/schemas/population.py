# made by murari ambati
"""Population explorer schemas."""

from pydantic import BaseModel


class CountyContext(BaseModel):
    county_fips: str
    county_name: str | None = None
    state_name: str | None = None
    mammography_prevalence: float | None = None
    transportation_barrier_pct: float | None = None
    food_insecurity_pct: float | None = None
    social_needs_index: float | None = None

    model_config = {"from_attributes": True}


class RouteImpactRow(BaseModel):
    stratum: str
    recommended_route: str
    detection_opportunity: float
    false_positive_rate: float
    adherence_prediction: float
