# made by murari ambati
"""Simulation run database model."""

import uuid

from sqlalchemy import Column, DateTime, Float, ForeignKey, Integer, String
from sqlalchemy.dialects.postgresql import JSONB, UUID
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func

from backend.app.db.base import Base


class SimulationRun(Base):
    __tablename__ = "simulation_runs"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    patient_id = Column(UUID(as_uuid=True), ForeignKey("patients.id"), nullable=False)
    created_at = Column(DateTime(timezone=True), server_default=func.now())

    # Simulation config
    num_trajectories = Column(Integer, default=1000)
    horizon_years = Column(Integer, default=10)
    status = Column(String(20), default="pending")  # pending, running, completed, failed

    # Results
    candidate_routes = Column(JSONB, nullable=True)
    pareto_frontier = Column(JSONB, nullable=True)
    best_route_id = Column(String(50), nullable=True)
    value_of_information = Column(JSONB, nullable=True)

    # Summary metrics
    detection_opportunity = Column(Float, nullable=True)
    false_positive_rate = Column(Float, nullable=True)
    biopsy_burden = Column(Float, nullable=True)
    adherence_score = Column(Float, nullable=True)

    # Relationships
    patient = relationship("Patient", back_populates="simulation_runs")
