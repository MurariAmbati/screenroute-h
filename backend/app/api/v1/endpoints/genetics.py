# made by murari ambati
"""
New API endpoints: genetics, shared decision-making, notifications, reports, consent, feature flags.
"""

from fastapi import APIRouter, Depends

router = APIRouter(prefix="/genetics", tags=["genetics"])


@router.post("/test-results")
async def submit_genetic_test(
    patient_id: str,
    test_type: str,
    results: dict,
):
    """Submit genetic test results for a patient."""
    from backend.app.services.genetic_risk import GeneticRiskService, GeneticTestType

    svc = GeneticRiskService()
    profile = await svc.process_genetic_test(
        patient_id=patient_id,
        test_type=GeneticTestType(test_type),
        results=results,
    )
    return {
        "patient_id": patient_id,
        "has_high_penetrance": profile.has_high_penetrance_mutation,
        "has_moderate_penetrance": profile.has_moderate_penetrance_mutation,
        "prs": {
            "score": profile.prs.score if profile.prs else None,
            "percentile": profile.prs.percentile if profile.prs else None,
            "category": profile.prs.risk_category if profile.prs else None,
        },
        "screening_adjustments": svc.compute_genetic_risk_modifier(profile),
    }


@router.get("/risk-modifier/{patient_id}")
async def get_genetic_risk_modifier(patient_id: str):
    """Get genetic risk modifiers for screening policy adjustment."""
    return {"patient_id": patient_id, "genetic_risk_multiplier": 1.0}
