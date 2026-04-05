# made by murari ambati
"""Clinical report NLP endpoints."""

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from backend.app.dependencies import get_db
from backend.app.services.nlp_service import NLPService

router = APIRouter()


@router.post("/parse")
def parse_report(report_text: str, db: Session = Depends(get_db)):
    """Parse a radiology report and extract structured findings."""
    service = NLPService(db)
    return service.parse_report(report_text)


@router.post("/reason/{patient_id}")
def clinical_reasoning(patient_id: str, db: Session = Depends(get_db)):
    """Run LLM chain-of-thought clinical reasoning over patient history."""
    service = NLPService(db)
    return service.reason(patient_id)


@router.post("/summarize/{patient_id}")
def summarize_history(patient_id: str, db: Session = Depends(get_db)):
    """Summarize multi-exam radiology report history."""
    service = NLPService(db)
    return service.summarize(patient_id)
