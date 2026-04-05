# made by murari ambati
"""Risk assessment database model."""

import uuid

from sqlalchemy import Column, DateTime, Float, ForeignKey, String
from sqlalchemy.dialects.postgresql import JSONB, UUID
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func

from backend.app.db.base import Base


class RiskAssessment(Base):
    __tablename__ = "risk_assessments"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    patient_id = Column(UUID(as_uuid=True), ForeignKey("patients.id"), nullable=False)
    created_at = Column(DateTime(timezone=True), server_default=func.now())

    # Risk model outputs
    model_name = Column(String(50), nullable=False)  # bcsc_5yr, bcsc_6yr_advanced, gail, screenroute
    risk_score = Column(Float, nullable=True)
    risk_category = Column(String(30), nullable=True)  # average, intermediate, high

    # Detailed outputs
    five_year_invasive_risk = Column(Float, nullable=True)
    advanced_cancer_proxy = Column(Float, nullable=True)
    callback_probability = Column(Float, nullable=True)
    biopsy_burden = Column(Float, nullable=True)

    # Confidence / uncertainty
    confidence_lower = Column(Float, nullable=True)
    confidence_upper = Column(Float, nullable=True)
    conformal_interval = Column(JSONB, nullable=True)

    # Input snapshot
    input_snapshot = Column(JSONB, nullable=True)

    # Relationships
    patient = relationship("Patient", back_populates="risk_assessments")
