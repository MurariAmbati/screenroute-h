# made by murari ambati
"""
Shared decision-making (SDM) service.

Implements the Ottawa Decision Support Framework for patient-clinician
shared decision-making about cancer screening options. Generates
decision aids, captures patient preferences, and produces structured
decision summaries.
"""

from __future__ import annotations

import uuid
from datetime import datetime, timezone
from enum import Enum

from pydantic import BaseModel, Field


class DecisionState(str, Enum):
    NOT_STARTED = "not_started"
    INFORMATION_GATHERING = "information_gathering"
    VALUES_CLARIFICATION = "values_clarification"
    DELIBERATION = "deliberation"
    DECISION_MADE = "decision_made"
    IMPLEMENTED = "implemented"
    FOLLOW_UP = "follow_up"


class ValueDimension(str, Enum):
    CANCER_DETECTION = "early_cancer_detection"
    FALSE_POSITIVE_AVOIDANCE = "avoiding_false_positives"
    OVERDIAGNOSIS_CONCERN = "minimizing_overdiagnosis"
    RADIATION_MINIMIZATION = "minimizing_radiation"
    PEACE_OF_MIND = "peace_of_mind"
    CONVENIENCE = "convenience_accessibility"
    COST = "cost_consideration"
    FAMILY_HISTORY_CONCERN = "family_history_worry"


class PatientPreferences(BaseModel):
    patient_id: str
    value_weights: dict[str, float] = Field(
        default_factory=lambda: {v.value: 0.5 for v in ValueDimension}
    )
    risk_tolerance: float = 0.5  # 0 = very risk-averse, 1 = risk-tolerant
    screening_anxiety_level: float = 0.5  # 0 = no anxiety, 1 = high
    information_preference: str = "moderate"  # minimal, moderate, detailed
    decision_style: str = "collaborative"  # autonomous, collaborative, clinician-led
    cultural_considerations: list[str] = Field(default_factory=list)
    language_preference: str = "en"


class DecisionOption(BaseModel):
    option_id: str
    name: str
    description: str
    modality: str
    interval_months: int
    supplemental_tests: list[str] = Field(default_factory=list)
    benefits: dict[str, float] = Field(default_factory=dict)
    harms: dict[str, float] = Field(default_factory=dict)
    costs: dict[str, float] = Field(default_factory=dict)
    evidence_quality: str = "moderate"
    guideline_source: str | None = None


class DecisionSession(BaseModel):
    session_id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    patient_id: str
    clinician_id: str | None = None
    state: DecisionState = DecisionState.NOT_STARTED
    started_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    completed_at: datetime | None = None
    preferences: PatientPreferences | None = None
    options_presented: list[DecisionOption] = Field(default_factory=list)
    selected_option_id: str | None = None
    decision_confidence: float | None = None
    decisional_conflict_score: float | None = None
    notes: str = ""


class SharedDecisionMakingService:
    """Orchestrates the shared decision-making process."""

    def __init__(self):
        self._sessions: dict[str, DecisionSession] = {}

    async def start_session(
        self,
        patient_id: str,
        clinician_id: str | None = None,
    ) -> DecisionSession:
        session = DecisionSession(
            patient_id=patient_id,
            clinician_id=clinician_id,
            state=DecisionState.INFORMATION_GATHERING,
        )
        self._sessions[session.session_id] = session
        return session

    async def generate_decision_options(
        self,
        session_id: str,
        risk_profile: dict,
    ) -> list[DecisionOption]:
        """Generate personalized screening options based on risk profile."""
        five_yr = risk_profile.get("five_year_risk", 0.015)
        density = risk_profile.get("breast_density", "b")

        options = [
            DecisionOption(
                option_id="annual_mammo",
                name="Annual Mammography",
                description="Yearly screening mammogram, recommended by ACR for average-risk women.",
                modality="mammography",
                interval_months=12,
                benefits={
                    "cancer_detection_rate": 0.85,
                    "early_stage_detection": 0.78,
                    "mortality_reduction": 0.30,
                },
                harms={
                    "false_positive_10yr": 0.61,
                    "unnecessary_biopsy_10yr": 0.07,
                    "overdiagnosis_rate": 0.10,
                    "radiation_msv_per_exam": 0.4,
                },
                guideline_source="ACR",
            ),
            DecisionOption(
                option_id="biennial_mammo",
                name="Biennial Mammography",
                description="Mammogram every 2 years, recommended by USPSTF for average-risk women 50-74.",
                modality="mammography",
                interval_months=24,
                benefits={
                    "cancer_detection_rate": 0.76,
                    "early_stage_detection": 0.70,
                    "mortality_reduction": 0.25,
                },
                harms={
                    "false_positive_10yr": 0.42,
                    "unnecessary_biopsy_10yr": 0.04,
                    "overdiagnosis_rate": 0.06,
                    "radiation_msv_per_exam": 0.4,
                },
                guideline_source="USPSTF",
            ),
            DecisionOption(
                option_id="personalized",
                name="ScreenRoute Personalized",
                description="AI-optimized schedule based on your individual risk profile.",
                modality="mammography",
                interval_months=int(18 if five_yr < 0.02 else 12),
                benefits={
                    "cancer_detection_rate": 0.82,
                    "early_stage_detection": 0.80,
                    "mortality_reduction": 0.32,
                },
                harms={
                    "false_positive_10yr": 0.38,
                    "unnecessary_biopsy_10yr": 0.035,
                    "overdiagnosis_rate": 0.05,
                    "radiation_msv_per_exam": 0.4,
                },
                guideline_source="ScreenRoute",
            ),
        ]

        # Add MRI option for dense breasts or high-risk
        if density in ("c", "d") or five_yr > 0.03:
            options.append(
                DecisionOption(
                    option_id="mammo_plus_mri",
                    name="Mammography + Breast MRI",
                    description="Annual mammogram plus breast MRI for high-risk or dense breast patients.",
                    modality="mammography+mri",
                    interval_months=12,
                    supplemental_tests=["breast_mri"],
                    benefits={
                        "cancer_detection_rate": 0.94,
                        "early_stage_detection": 0.90,
                        "mortality_reduction": 0.38,
                    },
                    harms={
                        "false_positive_10yr": 0.73,
                        "unnecessary_biopsy_10yr": 0.10,
                        "overdiagnosis_rate": 0.12,
                        "radiation_msv_per_exam": 0.4,
                    },
                    costs={"estimated_annual_usd": 3500},
                    guideline_source="NCCN",
                )
            )

        session = self._sessions.get(session_id)
        if session:
            session.options_presented = options
        return options

    async def capture_preferences(
        self,
        session_id: str,
        preferences: PatientPreferences,
    ) -> dict:
        """Capture and score patient value preferences."""
        session = self._sessions.get(session_id)
        if not session:
            return {"error": "Session not found"}

        session.preferences = preferences
        session.state = DecisionState.VALUES_CLARIFICATION

        # Score each option against patient values
        scored_options = []
        for option in session.options_presented:
            score = self._score_option(option, preferences)
            scored_options.append({
                "option_id": option.option_id,
                "name": option.name,
                "alignment_score": round(score, 3),
            })

        scored_options.sort(key=lambda x: x["alignment_score"], reverse=True)
        return {"scored_options": scored_options}

    def _score_option(
        self,
        option: DecisionOption,
        prefs: PatientPreferences,
    ) -> float:
        score = 0.0
        benefit_weight = prefs.value_weights.get(ValueDimension.CANCER_DETECTION.value, 0.5)
        score += option.benefits.get("cancer_detection_rate", 0) * benefit_weight

        fp_weight = prefs.value_weights.get(ValueDimension.FALSE_POSITIVE_AVOIDANCE.value, 0.5)
        score -= option.harms.get("false_positive_10yr", 0) * fp_weight

        od_weight = prefs.value_weights.get(ValueDimension.OVERDIAGNOSIS_CONCERN.value, 0.5)
        score -= option.harms.get("overdiagnosis_rate", 0) * od_weight

        rad_weight = prefs.value_weights.get(ValueDimension.RADIATION_MINIMIZATION.value, 0.5)
        score -= option.harms.get("radiation_msv_per_exam", 0) * rad_weight * 0.1

        return score

    async def make_decision(
        self,
        session_id: str,
        selected_option_id: str,
        confidence: float,
        notes: str = "",
    ) -> DecisionSession:
        session = self._sessions.get(session_id)
        if not session:
            raise ValueError("Session not found")

        session.selected_option_id = selected_option_id
        session.decision_confidence = confidence
        session.state = DecisionState.DECISION_MADE
        session.completed_at = datetime.now(timezone.utc)
        session.notes = notes
        return session

    async def compute_decisional_conflict(
        self,
        session_id: str,
        responses: dict[str, int],
    ) -> float:
        """Compute SURE (Sure of myself, Understand, Risk-benefit ratio, Encouragement) score."""
        sure_items = ["sure_of_decision", "understand_options", "clear_on_values", "have_support"]
        score = sum(responses.get(item, 0) for item in sure_items)
        dcs = 1.0 - (score / (len(sure_items) * 4))  # 4-point scale

        session = self._sessions.get(session_id)
        if session:
            session.decisional_conflict_score = dcs

        return dcs
