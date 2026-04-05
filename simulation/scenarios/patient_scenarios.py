# made by murari ambati
"""Pre-defined patient scenarios for simulation and demo."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any


@dataclass
class PatientScenario:
    """A predefined patient scenario for simulation."""
    name: str
    description: str
    age: int
    risk_factors: dict[str, Any]
    screening_history: list[dict[str, Any]] = field(default_factory=list)
    expected_outcome: str = ""
    tags: list[str] = field(default_factory=list)


# --- Demo Patient Scenarios ---

AVERAGE_RISK_50 = PatientScenario(
    name="Average Risk 50F",
    description="50-year-old woman with no significant risk factors",
    age=50,
    risk_factors={
        "family_history": False,
        "brca_status": "negative",
        "breast_density": 2,  # Scattered fibroglandular
        "bmi": 25.0,
        "prior_biopsies": 0,
        "hormone_therapy": False,
        "ethnicity": "white",
        "menarche_age": 13,
        "first_birth_age": 28,
    },
    screening_history=[
        {"date": "2022-01-15", "modality": "mammography", "birads": 1, "density": 2},
        {"date": "2023-01-20", "modality": "mammography", "birads": 2, "density": 2},
    ],
    expected_outcome="Standard biennial mammography",
    tags=["average_risk", "demo", "baseline"],
)

HIGH_RISK_DENSE_45 = PatientScenario(
    name="High Risk Dense 45F",
    description="45-year-old with family history, dense breasts, prior biopsy",
    age=45,
    risk_factors={
        "family_history": True,
        "first_degree_relatives_bc": 2,
        "brca_status": "untested",
        "breast_density": 4,  # Extremely dense
        "bmi": 22.0,
        "prior_biopsies": 1,
        "prior_biopsy_atypia": True,
        "hormone_therapy": False,
        "ethnicity": "ashkenazi_jewish",
        "menarche_age": 11,
        "first_birth_age": None,  # Nulliparous
    },
    screening_history=[
        {"date": "2023-03-10", "modality": "mammography", "birads": 0, "density": 4},
        {"date": "2023-04-05", "modality": "ultrasound", "birads": 3},
        {"date": "2023-10-05", "modality": "mammography", "birads": 2, "density": 4},
    ],
    expected_outcome="Annual mammography + supplemental MRI, genetic counseling referral",
    tags=["high_risk", "dense_breasts", "demo", "complex"],
)

BRCA_CARRIER_32 = PatientScenario(
    name="BRCA1 Carrier 32F",
    description="32-year-old known BRCA1 carrier, no prior cancer",
    age=32,
    risk_factors={
        "family_history": True,
        "first_degree_relatives_bc": 1,
        "brca_status": "brca1_positive",
        "breast_density": 3,
        "bmi": 23.0,
        "prior_biopsies": 0,
        "hormone_therapy": False,
        "ethnicity": "white",
        "menarche_age": 12,
        "first_birth_age": None,
    },
    screening_history=[
        {"date": "2024-01-15", "modality": "breast_mri", "birads": 1},
        {"date": "2024-07-15", "modality": "mammography", "birads": 1, "density": 3},
    ],
    expected_outcome="Annual MRI + annual mammography alternating every 6 months",
    tags=["very_high_risk", "brca", "demo", "young"],
)

POST_TREATMENT_62 = PatientScenario(
    name="Post-Treatment 62F",
    description="62-year-old with prior DCIS, post-treatment surveillance",
    age=62,
    risk_factors={
        "family_history": False,
        "brca_status": "negative",
        "breast_density": 2,
        "bmi": 28.0,
        "prior_biopsies": 2,
        "prior_cancer": True,
        "prior_cancer_type": "DCIS",
        "treatment_year": 2020,
        "hormone_therapy": True,
        "tamoxifen": True,
        "ethnicity": "black",
        "menarche_age": 12,
        "first_birth_age": 24,
    },
    screening_history=[
        {"date": "2023-06-10", "modality": "mammography", "birads": 2, "density": 2},
        {"date": "2024-06-15", "modality": "mammography", "birads": 2, "density": 2},
    ],
    expected_outcome="Annual mammography with close surveillance",
    tags=["post_treatment", "dcis", "demo", "surveillance"],
)

RURAL_UNDERSCREENED_55 = PatientScenario(
    name="Rural Underscreened 55F",
    description="55-year-old in rural area, no screening in 5+ years",
    age=55,
    risk_factors={
        "family_history": False,
        "brca_status": "untested",
        "breast_density": 3,
        "bmi": 32.0,
        "prior_biopsies": 0,
        "hormone_therapy": False,
        "ethnicity": "hispanic",
        "menarche_age": 12,
        "first_birth_age": 20,
        "rural": True,
        "insurance": "medicaid",
    },
    screening_history=[
        {"date": "2019-02-20", "modality": "mammography", "birads": 1, "density": 3},
    ],
    expected_outcome="Immediate mammography, catch-up screening, access counseling",
    tags=["underscreened", "rural", "demo", "equity"],
)

ALL_SCENARIOS = {
    "average_risk_50": AVERAGE_RISK_50,
    "high_risk_dense_45": HIGH_RISK_DENSE_45,
    "brca_carrier_32": BRCA_CARRIER_32,
    "post_treatment_62": POST_TREATMENT_62,
    "rural_underscreened_55": RURAL_UNDERSCREENED_55,
}
