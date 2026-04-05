# made by murari ambati
"""Clinical guideline definitions for breast cancer screening.

Encodes the major screening guidelines (USPSTF, ACS, ACR, NCCN, EUSOBI)
as structured rules for comparison against the learned policy.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum
from typing import Any


class RiskCategory(str, Enum):
    AVERAGE = "average"
    INTERMEDIATE = "intermediate"
    HIGH = "high"
    VERY_HIGH = "very_high"


class ScreeningModality(str, Enum):
    MAMMOGRAPHY = "mammography"
    TOMOSYNTHESIS = "tomosynthesis"
    BREAST_MRI = "breast_mri"
    ULTRASOUND = "ultrasound"
    NONE = "none"


@dataclass
class ScreeningRecommendation:
    """A single screening recommendation from a guideline."""
    modality: ScreeningModality
    interval_months: int
    start_age: int
    end_age: int | None = None
    risk_category: RiskCategory = RiskCategory.AVERAGE
    conditions: list[str] = field(default_factory=list)
    grade: str = ""  # Evidence grade (A, B, C, etc.)
    rationale: str = ""


@dataclass
class ClinicalGuideline:
    """A complete clinical guideline for breast screening."""
    name: str
    organization: str
    year: int
    version: str
    recommendations: list[ScreeningRecommendation]
    url: str = ""


# --- USPSTF 2024 ---
USPSTF = ClinicalGuideline(
    name="USPSTF Breast Cancer Screening",
    organization="U.S. Preventive Services Task Force",
    year=2024,
    version="2024 (draft)",
    url="https://www.uspreventiveservicestaskforce.org/",
    recommendations=[
        ScreeningRecommendation(
            modality=ScreeningModality.MAMMOGRAPHY,
            interval_months=24,
            start_age=40,
            end_age=74,
            risk_category=RiskCategory.AVERAGE,
            grade="B",
            rationale="Biennial mammography for average-risk women aged 40-74",
        ),
    ],
)

# --- ACS 2023 ---
ACS = ClinicalGuideline(
    name="ACS Breast Cancer Screening",
    organization="American Cancer Society",
    year=2023,
    version="2023",
    recommendations=[
        ScreeningRecommendation(
            modality=ScreeningModality.MAMMOGRAPHY,
            interval_months=12,
            start_age=45,
            end_age=54,
            risk_category=RiskCategory.AVERAGE,
            grade="Strong",
            rationale="Annual mammography for women aged 45-54",
        ),
        ScreeningRecommendation(
            modality=ScreeningModality.MAMMOGRAPHY,
            interval_months=24,
            start_age=55,
            end_age=None,
            risk_category=RiskCategory.AVERAGE,
            grade="Qualified",
            rationale="Biennial mammography for women 55+ (option annual)",
        ),
        ScreeningRecommendation(
            modality=ScreeningModality.MAMMOGRAPHY,
            interval_months=12,
            start_age=40,
            end_age=44,
            risk_category=RiskCategory.AVERAGE,
            grade="Qualified",
            rationale="Option to begin annual screening at 40-44",
            conditions=["patient_preference"],
        ),
    ],
)

# --- ACR 2023 ---
ACR = ClinicalGuideline(
    name="ACR Breast Cancer Screening",
    organization="American College of Radiology",
    year=2023,
    version="2023",
    recommendations=[
        ScreeningRecommendation(
            modality=ScreeningModality.MAMMOGRAPHY,
            interval_months=12,
            start_age=40,
            end_age=None,
            risk_category=RiskCategory.AVERAGE,
            grade="Strong",
            rationale="Annual mammography starting at age 40",
        ),
        ScreeningRecommendation(
            modality=ScreeningModality.BREAST_MRI,
            interval_months=12,
            start_age=25,
            end_age=None,
            risk_category=RiskCategory.HIGH,
            grade="Strong",
            rationale="Annual breast MRI for high-risk women (≥20% lifetime)",
            conditions=["lifetime_risk_gte_20pct"],
        ),
    ],
)

# --- NCCN 2024 ---
NCCN = ClinicalGuideline(
    name="NCCN Breast Cancer Screening",
    organization="National Comprehensive Cancer Network",
    year=2024,
    version="1.2024",
    recommendations=[
        ScreeningRecommendation(
            modality=ScreeningModality.MAMMOGRAPHY,
            interval_months=12,
            start_age=40,
            end_age=None,
            risk_category=RiskCategory.AVERAGE,
            grade="Category 1",
            rationale="Annual mammography for average risk from age 40",
        ),
        ScreeningRecommendation(
            modality=ScreeningModality.BREAST_MRI,
            interval_months=12,
            start_age=25,
            end_age=None,
            risk_category=RiskCategory.VERY_HIGH,
            grade="Category 1",
            rationale="Annual MRI + mammography for BRCA carriers",
            conditions=["brca_carrier"],
        ),
        ScreeningRecommendation(
            modality=ScreeningModality.BREAST_MRI,
            interval_months=12,
            start_age=25,
            end_age=None,
            risk_category=RiskCategory.HIGH,
            grade="Category 2A",
            rationale="Consider annual MRI for ≥20% lifetime risk",
            conditions=["lifetime_risk_gte_20pct"],
        ),
    ],
)

# --- EUSOBI 2022 ---
EUSOBI = ClinicalGuideline(
    name="EUSOBI Breast Cancer Screening",
    organization="European Society of Breast Imaging",
    year=2022,
    version="2022",
    recommendations=[
        ScreeningRecommendation(
            modality=ScreeningModality.MAMMOGRAPHY,
            interval_months=24,
            start_age=50,
            end_age=69,
            risk_category=RiskCategory.AVERAGE,
            grade="Strong",
            rationale="Biennial mammography for average-risk women 50-69",
        ),
        ScreeningRecommendation(
            modality=ScreeningModality.BREAST_MRI,
            interval_months=12,
            start_age=30,
            end_age=None,
            risk_category=RiskCategory.VERY_HIGH,
            grade="Strong",
            rationale="Annual MRI for extremely high-risk women",
            conditions=["brca_carrier", "chest_radiation_history"],
        ),
    ],
)

ALL_GUIDELINES = {
    "uspstf": USPSTF,
    "acs": ACS,
    "acr": ACR,
    "nccn": NCCN,
    "eusobi": EUSOBI,
}
