# made by murari ambati
"""
Report generation API endpoints.
"""

from fastapi import APIRouter

router = APIRouter(prefix="/reports", tags=["reports"])


@router.post("/risk-summary/{patient_id}")
async def generate_risk_summary(patient_id: str, format: str = "html"):
    """Generate a patient risk summary report."""
    from backend.app.services.report_generator import ReportGenerator, ReportFormat

    gen = ReportGenerator()
    report = await gen.generate_risk_summary(
        patient_id=patient_id,
        risk_data={},
        format=ReportFormat(format),
    )
    return report.model_dump()


@router.post("/screening-recommendation/{patient_id}")
async def generate_screening_recommendation(patient_id: str):
    """Generate a screening recommendation report."""
    from backend.app.services.report_generator import ReportGenerator

    gen = ReportGenerator()
    report = await gen.generate_screening_recommendation(
        patient_id=patient_id,
        risk_data={},
        policy_result={},
    )
    return report.model_dump()


@router.post("/decision-aid/{session_id}")
async def generate_decision_aid(session_id: str):
    """Generate a shared decision-making aid document."""
    from backend.app.services.report_generator import ReportGenerator

    gen = ReportGenerator()
    report = await gen.generate_shared_decision_aid(
        session_data={"session_id": session_id}
    )
    return report.model_dump()
