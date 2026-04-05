# made by murari ambati
"""Imaging study database model."""

import uuid

from sqlalchemy import Column, DateTime, ForeignKey, String, Text
from sqlalchemy.dialects.postgresql import JSONB, UUID
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func

from backend.app.db.base import Base


class ImagingStudy(Base):
    __tablename__ = "imaging_studies"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    patient_id = Column(UUID(as_uuid=True), ForeignKey("patients.id"), nullable=False)
    created_at = Column(DateTime(timezone=True), server_default=func.now())

    # DICOM metadata
    study_instance_uid = Column(String(128), unique=True, nullable=True)
    study_date = Column(DateTime(timezone=True), nullable=True)
    modality = Column(String(10), nullable=True)  # MG, MR, US
    body_part = Column(String(20), default="BREAST")
    laterality = Column(String(10), nullable=True)  # LEFT, RIGHT, BILATERAL

    # Orthanc reference
    orthanc_study_id = Column(String(100), nullable=True)

    # AI results
    density_classification = Column(String(1), nullable=True)
    birads_prediction = Column(String(10), nullable=True)
    lesion_annotations = Column(JSONB, nullable=True)
    image_embeddings_path = Column(String(500), nullable=True)

    notes = Column(Text, nullable=True)

    # Relationships
    patient = relationship("Patient", back_populates="imaging_studies")
