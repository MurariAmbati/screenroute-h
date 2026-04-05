# made by murari ambati
"""Screening episode database model."""

import uuid

from sqlalchemy import Column, DateTime, ForeignKey, Integer, String, Text
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func

from backend.app.db.base import Base


class ScreeningEpisode(Base):
    __tablename__ = "screening_episodes"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    patient_id = Column(UUID(as_uuid=True), ForeignKey("patients.id"), nullable=False)
    created_at = Column(DateTime(timezone=True), server_default=func.now())

    # Episode data
    episode_type = Column(String(50), nullable=False)  # routine_negative, callback, etc.
    exam_date = Column(DateTime(timezone=True), nullable=True)
    birads_assessment = Column(Integer, nullable=True)  # 0–6
    breast_density = Column(String(1), nullable=True)  # a, b, c, d
    callback = Column(Integer, default=0)
    biopsy_performed = Column(Integer, default=0)
    biopsy_result = Column(String(30), nullable=True)  # benign, high_risk, malignant
    state_at_episode = Column(String(50), nullable=True)  # FSM state
    notes = Column(Text, nullable=True)

    # Sequence ordering
    episode_sequence = Column(Integer, nullable=True)

    # Relationships
    patient = relationship("Patient", back_populates="screening_episodes")
