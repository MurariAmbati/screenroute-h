# made by murari ambati
"""Causal analysis schemas."""

from pydantic import BaseModel


class InterventionRequest(BaseModel):
    variable: str  # e.g., "screening_route", "density", "access"
    value: str  # e.g., "annual", "heterogeneously_dense", "low"
    patient_context: dict | None = None


class CausalEffectResponse(BaseModel):
    intervention: str
    ate: float  # average treatment effect
    ite: float | None = None  # individual treatment effect
    cate: float | None = None  # conditional average treatment effect
    confidence_interval: list[float] | None = None
    affected_outcomes: list[dict] = []
    dag_edges_used: list[dict] = []
