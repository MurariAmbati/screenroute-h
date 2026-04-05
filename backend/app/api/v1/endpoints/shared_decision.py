# made by murari ambati
"""
Shared decision-making API endpoints.
"""

from fastapi import APIRouter

router = APIRouter(prefix="/shared-decision", tags=["shared-decision-making"])


@router.post("/sessions")
async def start_sdm_session(patient_id: str, clinician_id: str | None = None):
    """Start a new shared decision-making session."""
    from backend.app.services.shared_decision import SharedDecisionMakingService

    svc = SharedDecisionMakingService()
    session = await svc.start_session(patient_id, clinician_id)
    return session.model_dump()


@router.post("/sessions/{session_id}/options")
async def generate_options(session_id: str, risk_profile: dict):
    """Generate personalized screening options for the session."""
    from backend.app.services.shared_decision import SharedDecisionMakingService

    svc = SharedDecisionMakingService()
    options = await svc.generate_decision_options(session_id, risk_profile)
    return {"options": [o.model_dump() for o in options]}


@router.post("/sessions/{session_id}/preferences")
async def capture_preferences(session_id: str, preferences: dict):
    """Capture patient value preferences and score options."""
    from backend.app.services.shared_decision import (
        SharedDecisionMakingService,
        PatientPreferences,
    )

    svc = SharedDecisionMakingService()
    prefs = PatientPreferences(**preferences)
    scored = await svc.capture_preferences(session_id, prefs)
    return scored


@router.post("/sessions/{session_id}/decide")
async def make_decision(
    session_id: str,
    selected_option_id: str,
    confidence: float,
    notes: str = "",
):
    """Record the patient's screening decision."""
    from backend.app.services.shared_decision import SharedDecisionMakingService

    svc = SharedDecisionMakingService()
    session = await svc.make_decision(session_id, selected_option_id, confidence, notes)
    return session.model_dump()


@router.post("/sessions/{session_id}/conflict-score")
async def compute_decisional_conflict(session_id: str, responses: dict[str, int]):
    """Compute SURE decisional conflict score."""
    from backend.app.services.shared_decision import SharedDecisionMakingService

    svc = SharedDecisionMakingService()
    score = await svc.compute_decisional_conflict(session_id, responses)
    return {"session_id": session_id, "decisional_conflict_score": score}
