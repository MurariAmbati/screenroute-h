# made by murari ambati
"""Screening state schemas."""

from pydantic import BaseModel


class ScreeningHistoryInput(BaseModel):
    num_prior_mammograms: int = 0
    months_since_last_mammogram: int | None = None
    prior_birads_assessments: list[int] = []
    prior_callbacks: int = 0
    prior_biopsies_benign: int = 0
    prior_biopsies_high_risk: int = 0
    comparison_films_available: bool = False


class ScreeningStateOutput(BaseModel):
    current_state: str  # routine_negative, callback, probably_benign, etc.
    state_confidence: float
    episode_count: int
    last_birads: int | None = None
    last_density: str | None = None
    months_since_last_exam: int | None = None
    risk_trajectory: str | None = None  # stable, increasing, decreasing
