# made by murari ambati
"""Patient database model."""

import uuid

from sqlalchemy import Boolean, Column, DateTime, Float, Integer, String, Text
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func

from backend.app.db.base import Base


class Patient(Base):
    __tablename__ = "patients"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), onupdate=func.now())

    # Baseline profile
    age = Column(Integer, nullable=False)
    race_ethnicity = Column(String(50), nullable=True)
    menopausal_status = Column(String(20), nullable=True)
    bmi = Column(Float, nullable=True)
    age_at_first_birth = Column(Integer, nullable=True)
    age_at_menarche = Column(Integer, nullable=True)
    hormone_therapy = Column(Boolean, default=False)
    family_history_first_degree = Column(Boolean, default=False)
    num_first_degree_relatives = Column(Integer, default=0)
    biopsy_history = Column(String(30), nullable=True)
    num_prior_biopsies = Column(Integer, default=0)
    known_genetic_high_risk = Column(Boolean, default=False)
    chest_radiation_history = Column(Boolean, default=False)

    # Context
    county_fips = Column(String(10), nullable=True)
    notes = Column(Text, nullable=True)

    # FHIR reference
    fhir_id = Column(String(100), nullable=True)

    # Relationships
    screening_episodes = relationship("ScreeningEpisode", back_populates="patient")
    imaging_studies = relationship("ImagingStudy", back_populates="patient")
    risk_assessments = relationship("RiskAssessment", back_populates="patient")
    simulation_runs = relationship("SimulationRun", back_populates="patient")
