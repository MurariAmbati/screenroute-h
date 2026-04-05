# made by murari ambati
"""Population context database model — county/community-level data."""

import uuid

from sqlalchemy import Column, DateTime, Float, String
from sqlalchemy.dialects.postgresql import JSONB, UUID
from sqlalchemy.sql import func

from backend.app.db.base import Base


class PopulationContext(Base):
    __tablename__ = "population_context"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    created_at = Column(DateTime(timezone=True), server_default=func.now())

    # Geographic identifiers
    county_fips = Column(String(10), unique=True, nullable=False)
    state_fips = Column(String(5), nullable=True)
    county_name = Column(String(100), nullable=True)
    state_name = Column(String(50), nullable=True)

    # Screening prevalence (NCI SAE)
    mammography_prevalence = Column(Float, nullable=True)

    # CDC PLACES metrics
    preventive_visits_pct = Column(Float, nullable=True)
    transportation_barrier_pct = Column(Float, nullable=True)
    food_insecurity_pct = Column(Float, nullable=True)
    housing_instability_pct = Column(Float, nullable=True)
    financial_hardship_pct = Column(Float, nullable=True)

    # Extended context
    social_needs_index = Column(Float, nullable=True)
    raw_data = Column(JSONB, nullable=True)
