# made by murari ambati
"""Pydantic validation schemas for patient data, screening records, and imaging metadata.

These schemas enforce data quality at ingestion time across all pipelines.
"""

from __future__ import annotations

from datetime import date, datetime
from enum import Enum
from typing import Any

from pydantic import BaseModel, Field, field_validator


class Sex(str, Enum):
    FEMALE = "female"
    MALE = "male"
    OTHER = "other"


class RaceEthnicity(str, Enum):
    WHITE = "white"
    BLACK = "black"
    ASIAN = "asian"
    HISPANIC = "hispanic"
    NATIVE_AMERICAN = "native_american"
    PACIFIC_ISLANDER = "pacific_islander"
    MULTIRACIAL = "multiracial"
    OTHER = "other"
    UNKNOWN = "unknown"


class BreastDensity(str, Enum):
    ALMOST_ENTIRELY_FATTY = "a"
    SCATTERED = "b"
    HETEROGENEOUSLY_DENSE = "c"
    EXTREMELY_DENSE = "d"


class BIRADSAssessment(int, Enum):
    INCOMPLETE = 0
    NEGATIVE = 1
    BENIGN = 2
    PROBABLY_BENIGN = 3
    SUSPICIOUS = 4
    HIGHLY_SUGGESTIVE = 5
    KNOWN_MALIGNANCY = 6


class MenopauseStatus(str, Enum):
    PRE = "pre"
    PERI = "peri"
    POST = "post"
    UNKNOWN = "unknown"


class PatientSchema(BaseModel):
    """Validated patient demographic and risk factor record."""
    patient_id: str = Field(..., min_length=1)
    age: int = Field(..., ge=18, le=120)
    sex: Sex = Sex.FEMALE
    race_ethnicity: RaceEthnicity = RaceEthnicity.UNKNOWN
    bmi: float | None = Field(None, ge=10, le=80)
    family_history_first_degree: int = Field(0, ge=0, le=10)
    family_history_second_degree: int = Field(0, ge=0, le=20)
    brca1_carrier: bool | None = None
    brca2_carrier: bool | None = None
    other_genetic_mutations: list[str] = Field(default_factory=list)
    prior_biopsies: int = Field(0, ge=0)
    atypical_hyperplasia: bool = False
    lobular_carcinoma_in_situ: bool = False
    prior_breast_cancer: bool = False
    prior_radiation_therapy: bool = False
    age_at_menarche: int | None = Field(None, ge=8, le=20)
    age_at_first_birth: int | None = Field(None, ge=12, le=55)
    menopause_status: MenopauseStatus = MenopauseStatus.UNKNOWN
    hrt_use: bool = False
    hrt_duration_years: float = 0
    breast_density: BreastDensity | None = None

    @field_validator("age")
    @classmethod
    def validate_screening_age(cls, v: int) -> int:
        if v < 25:
            pass  # Allow but flag — some high-risk protocols start at 25
        return v


class ScreeningRecordSchema(BaseModel):
    """A single screening episode."""
    record_id: str
    patient_id: str
    exam_date: date
    modality: str = Field(..., pattern=r"^(mammogram|mri|ultrasound|tomosynthesis|cesm)$")
    laterality: str | None = Field(None, pattern=r"^(left|right|bilateral)$")
    assessment: BIRADSAssessment
    breast_density: BreastDensity | None = None
    callback: bool = False
    biopsy_performed: bool = False
    biopsy_result: str | None = Field(None, pattern=r"^(benign|malignant|atypical|lcis|dcis)$")
    cancer_detected: bool = False
    interval_cancer: bool = False
    days_to_next_screen: int | None = Field(None, ge=0, le=3650)


class ImagingMetadataSchema(BaseModel):
    """DICOM-derived imaging metadata."""
    study_uid: str
    series_uid: str
    sop_uid: str
    patient_id: str
    study_date: date | None = None
    modality: str
    manufacturer: str | None = None
    model: str | None = None
    laterality: str | None = None
    view_position: str | None = None
    image_rows: int | None = Field(None, ge=1)
    image_cols: int | None = Field(None, ge=1)
    bits_allocated: int | None = Field(None, ge=8, le=32)
    pixel_spacing_mm: tuple[float, float] | None = None
    compression_type: str | None = None
    kvp: float | None = None
    exposure_mas: float | None = None


class CountyContextSchema(BaseModel):
    """County-level contextual data for population explorer."""
    fips_code: str = Field(..., pattern=r"^\d{5}$")
    county_name: str
    state: str = Field(..., min_length=2, max_length=2)
    population: int = Field(..., ge=0)
    mammography_rate: float = Field(..., ge=0, le=1)
    breast_cancer_incidence_per_100k: float = Field(..., ge=0)
    median_household_income: int = Field(0, ge=0)
    pct_uninsured: float = Field(0, ge=0, le=1)
    travel_time_to_facility_min: float = Field(0, ge=0)
