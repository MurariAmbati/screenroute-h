# made by murari ambati
"""Screening twin service — longitudinal patient screening view."""

from sqlalchemy.orm import Session


class ScreeningTwinService:
    def __init__(self, db: Session):
        self.db = db

    def get_timeline(self, patient_id: str) -> dict:
        """Build the screening timeline for a patient."""
        # TODO: assemble from screening_episodes table
        return {
            "patient_id": patient_id,
            "episodes": [],
            "density_trend": [],
            "birads_trend": [],
            "state_history": [],
        }

    def get_current_state(self, patient_id: str) -> dict:
        """Get the current screening state estimate for a patient."""
        return {
            "patient_id": patient_id,
            "state": "routine_negative",
            "confidence": 0.85,
            "months_since_last_exam": None,
        }
