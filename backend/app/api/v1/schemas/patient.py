# made by murari ambati
"""Patient schemas."""

from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, Field


class PatientCreate(BaseModel):
    age: int = Field(..., ge=18, le=100)
    race_ethnicity: str | None = None
    menopausal_status: str | None = None
    bmi: float | None = None
    age_at_first_birth: int | None = None
    age_at_menarche: int | None = None
    hormone_therapy: bool = False
    family_history_first_degree: bool = False
    num_first_degree_relatives: int = 0
    biopsy_history: str | None = None
    num_prior_biopsies: int = 0
    known_genetic_high_risk: bool = False
    chest_radiation_history: bool = False
    county_fips: str | None = None
    notes: str | None = None


class PatientResponse(BaseModel):
    id: UUID
    created_at: datetime | None = None
    age: int
    race_ethnicity: str | None = None
    menopausal_status: str | None = None
    bmi: float | None = None
    age_at_first_birth: int | None = None
    age_at_menarche: int | None = None
    hormone_therapy: bool
    family_history_first_degree: bool
    num_first_degree_relatives: int
    biopsy_history: str | None = None
    num_prior_biopsies: int
    known_genetic_high_risk: bool
    chest_radiation_history: bool
    county_fips: str | None = None

    model_config = {"from_attributes": True}
