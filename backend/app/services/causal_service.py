# made by murari ambati
"""Causal analysis service — DAG construction and do-calculus."""

from sqlalchemy.orm import Session

from backend.app.api.v1.schemas.causal import CausalEffectResponse, InterventionRequest


class CausalService:
    def __init__(self, db: Session):
        self.db = db

    def get_dag(self) -> dict:
        """Return the screening causal DAG for frontend visualization."""
        return {
            "nodes": [
                {"id": "age", "label": "Age", "type": "risk_factor"},
                {"id": "family_history", "label": "Family History", "type": "risk_factor"},
                {"id": "genetic_risk", "label": "Genetic Risk", "type": "risk_factor"},
                {"id": "density", "label": "Breast Density", "type": "risk_factor"},
                {"id": "baseline_risk", "label": "Baseline Risk", "type": "intermediate"},
                {"id": "sensitivity", "label": "Mammographic Sensitivity", "type": "intermediate"},
                {"id": "screening_route", "label": "Screening Route", "type": "action"},
                {"id": "detection", "label": "Detection", "type": "outcome"},
                {"id": "fp_rate", "label": "False Positive Rate", "type": "outcome"},
                {"id": "cancer_outcome", "label": "Cancer Outcome", "type": "outcome"},
                {"id": "access", "label": "Access Context", "type": "context"},
                {"id": "adherence", "label": "Adherence", "type": "intermediate"},
            ],
            "edges": [
                {"source": "age", "target": "baseline_risk"},
                {"source": "family_history", "target": "baseline_risk"},
                {"source": "genetic_risk", "target": "baseline_risk"},
                {"source": "density", "target": "sensitivity"},
                {"source": "baseline_risk", "target": "screening_route"},
                {"source": "sensitivity", "target": "screening_route"},
                {"source": "screening_route", "target": "detection"},
                {"source": "screening_route", "target": "fp_rate"},
                {"source": "detection", "target": "cancer_outcome"},
                {"source": "access", "target": "adherence"},
                {"source": "adherence", "target": "cancer_outcome"},
                {"source": "density", "target": "fp_rate"},
            ],
        }

    def intervene(self, request: InterventionRequest) -> CausalEffectResponse:
        """Apply a do-calculus intervention and estimate effects."""
        # TODO: connect to ml.screenroute.causal.intervention
        return CausalEffectResponse(
            intervention=f"do({request.variable} = {request.value})",
            ate=0.0,
            confidence_interval=[-0.05, 0.05],
            affected_outcomes=[],
            dag_edges_used=[],
        )

    def patient_effects(self, patient_id: str) -> dict:
        """Estimate individual treatment effects."""
        return {"patient_id": patient_id, "effects": []}
