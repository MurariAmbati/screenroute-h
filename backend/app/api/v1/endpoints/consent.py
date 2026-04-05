# made by murari ambati
"""
Consent management API endpoints.
"""

from fastapi import APIRouter

router = APIRouter(prefix="/consent", tags=["consent"])


@router.post("/grant")
async def grant_consent(
    patient_id: str,
    scope: str,
    purpose: str,
    duration_days: int | None = None,
):
    """Grant consent for a specific scope."""
    from backend.app.services.consent_manager import ConsentManager, ConsentScope

    mgr = ConsentManager()
    record = await mgr.grant_consent(
        patient_id=patient_id,
        scope=ConsentScope(scope),
        purpose=purpose,
        duration_days=duration_days,
    )
    return record.model_dump()


@router.post("/withdraw")
async def withdraw_consent(patient_id: str, scope: str):
    """Withdraw previously granted consent."""
    from backend.app.services.consent_manager import ConsentManager, ConsentScope

    mgr = ConsentManager()
    record = await mgr.withdraw_consent(patient_id, ConsentScope(scope))
    return {"withdrawn": record is not None}


@router.get("/{patient_id}/summary")
async def get_consent_summary(patient_id: str):
    """Get consent status for all scopes."""
    from backend.app.services.consent_manager import ConsentManager

    mgr = ConsentManager()
    summary = await mgr.get_consent_summary(patient_id)
    return {"patient_id": patient_id, "consents": summary}


@router.get("/{patient_id}/check/{scope}")
async def check_consent(patient_id: str, scope: str):
    """Check if a specific consent is currently active."""
    from backend.app.services.consent_manager import ConsentManager, ConsentScope

    mgr = ConsentManager()
    granted = await mgr.check_consent(patient_id, ConsentScope(scope))
    return {"patient_id": patient_id, "scope": scope, "granted": granted}
