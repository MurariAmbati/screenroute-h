# made by murari ambati
"""Clinical Trial Matching for breast cancer screening and prevention.

Automated matching of patients to relevant clinical trials based on
eligibility criteria, genomic profile, risk factors, and screening history.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import date, datetime
from enum import Enum
from typing import Any


class TrialPhase(str, Enum):
    PHASE_1 = "Phase 1"
    PHASE_2 = "Phase 2"
    PHASE_3 = "Phase 3"
    PHASE_4 = "Phase 4"
    NOT_APPLICABLE = "N/A"


class TrialStatus(str, Enum):
    RECRUITING = "Recruiting"
    NOT_YET_RECRUITING = "Not yet recruiting"
    ACTIVE_NOT_RECRUITING = "Active, not recruiting"
    COMPLETED = "Completed"
    SUSPENDED = "Suspended"


class CriterionType(str, Enum):
    AGE_RANGE = "age_range"
    GENDER = "gender"
    RISK_SCORE = "risk_score"
    GENETIC_MUTATION = "genetic_mutation"
    BREAST_DENSITY = "breast_density"
    MENOPAUSAL_STATUS = "menopausal_status"
    PRIOR_DIAGNOSIS = "prior_diagnosis"
    COMORBIDITY = "comorbidity"
    IMAGING_FINDING = "imaging_finding"
    BIOMARKER = "biomarker"
    MEDICATION = "medication"


@dataclass
class EligibilityCriterion:
    criterion_type: CriterionType
    operator: str  # "eq", "neq", "gt", "gte", "lt", "lte", "in", "not_in", "exists"
    value: Any
    is_inclusion: bool = True
    description: str = ""

    def evaluate(self, patient_value: Any) -> bool:
        if patient_value is None:
            return False

        if self.operator == "eq":
            return patient_value == self.value
        elif self.operator == "neq":
            return patient_value != self.value
        elif self.operator == "gt":
            return patient_value > self.value
        elif self.operator == "gte":
            return patient_value >= self.value
        elif self.operator == "lt":
            return patient_value < self.value
        elif self.operator == "lte":
            return patient_value <= self.value
        elif self.operator == "in":
            return patient_value in self.value
        elif self.operator == "not_in":
            return patient_value not in self.value
        elif self.operator == "exists":
            return patient_value is not None
        return False


@dataclass
class ClinicalTrial:
    nct_id: str
    title: str
    brief_summary: str
    phase: TrialPhase
    status: TrialStatus
    sponsor: str
    conditions: list[str]
    interventions: list[str]
    inclusion_criteria: list[EligibilityCriterion] = field(default_factory=list)
    exclusion_criteria: list[EligibilityCriterion] = field(default_factory=list)
    locations: list[str] = field(default_factory=list)
    start_date: date | None = None
    completion_date: date | None = None
    enrollment_target: int = 0
    contact_email: str = ""
    url: str = ""


@dataclass
class PatientProfile:
    patient_id: str
    age: int
    gender: str
    risk_5year: float
    risk_lifetime: float
    breast_density: str  # "a", "b", "c", "d"
    menopausal_status: str
    genetic_mutations: list[str] = field(default_factory=list)
    prior_diagnoses: list[str] = field(default_factory=list)
    comorbidities: list[str] = field(default_factory=list)
    current_medications: list[str] = field(default_factory=list)
    imaging_findings: list[str] = field(default_factory=list)
    biomarkers: dict[str, float] = field(default_factory=dict)
    location: str = ""
    preferences: dict[str, Any] = field(default_factory=dict)


@dataclass
class MatchResult:
    trial: ClinicalTrial
    match_score: float  # 0-1
    met_inclusion: list[str]
    unmet_inclusion: list[str]
    triggered_exclusion: list[str]
    unevaluated: list[str]
    distance_km: float | None = None
    recommendation: str = ""


class TrialMatcher:
    """Match patients to eligible clinical trials."""

    def __init__(self, trials: list[ClinicalTrial] | None = None):
        self.trials = trials or []
        self._build_screening_trials()

    def _build_screening_trials(self) -> None:
        """Populate with representative breast cancer screening/prevention trials."""
        screening_trials = [
            ClinicalTrial(
                nct_id="NCT_SCREEN_001",
                title="AI-Enhanced MRI Screening for High-Risk Women",
                brief_summary="Evaluating abbreviated breast MRI with AI-assisted reading for women at high lifetime risk.",
                phase=TrialPhase.PHASE_3,
                status=TrialStatus.RECRUITING,
                sponsor="Academic Medical Center",
                conditions=["Breast Cancer Screening", "High Risk"],
                interventions=["Abbreviated Breast MRI", "AI-assisted reading"],
                inclusion_criteria=[
                    EligibilityCriterion(CriterionType.AGE_RANGE, "gte", 30, description="Age >= 30"),
                    EligibilityCriterion(CriterionType.AGE_RANGE, "lte", 65, description="Age <= 65"),
                    EligibilityCriterion(CriterionType.RISK_SCORE, "gte", 0.20, description="Lifetime risk >= 20%"),
                    EligibilityCriterion(CriterionType.GENDER, "eq", "female", description="Female sex"),
                ],
                exclusion_criteria=[
                    EligibilityCriterion(CriterionType.PRIOR_DIAGNOSIS, "in", ["breast_cancer", "dcis"], is_inclusion=False, description="No prior breast cancer"),
                    EligibilityCriterion(CriterionType.COMORBIDITY, "eq", "mri_contraindication", is_inclusion=False, description="No MRI contraindication"),
                ],
            ),
            ClinicalTrial(
                nct_id="NCT_PREV_002",
                title="Low-Dose Tamoxifen for Intermediate Risk Women",
                brief_summary="Testing 5mg tamoxifen vs placebo for breast cancer prevention in intermediate-risk women.",
                phase=TrialPhase.PHASE_3,
                status=TrialStatus.RECRUITING,
                sponsor="National Cancer Institute",
                conditions=["Breast Cancer Prevention"],
                interventions=["Tamoxifen 5mg", "Placebo"],
                inclusion_criteria=[
                    EligibilityCriterion(CriterionType.AGE_RANGE, "gte", 35),
                    EligibilityCriterion(CriterionType.AGE_RANGE, "lte", 70),
                    EligibilityCriterion(CriterionType.RISK_SCORE, "gte", 0.017, description="5-year risk >= 1.7%"),
                    EligibilityCriterion(CriterionType.MENOPAUSAL_STATUS, "in", ["premenopausal", "postmenopausal"]),
                ],
                exclusion_criteria=[
                    EligibilityCriterion(CriterionType.COMORBIDITY, "in", ["vte", "stroke"], is_inclusion=False),
                    EligibilityCriterion(CriterionType.MEDICATION, "in", ["tamoxifen", "raloxifene", "aromatase_inhibitor"], is_inclusion=False),
                ],
            ),
            ClinicalTrial(
                nct_id="NCT_GENE_003",
                title="Olaparib Prevention in BRCA Carriers",
                brief_summary="PARP inhibitor for cancer prevention in unaffected BRCA1/2 mutation carriers.",
                phase=TrialPhase.PHASE_2,
                status=TrialStatus.RECRUITING,
                sponsor="Pharma Research",
                conditions=["BRCA Mutation Carrier", "Cancer Prevention"],
                interventions=["Olaparib", "Placebo"],
                inclusion_criteria=[
                    EligibilityCriterion(CriterionType.AGE_RANGE, "gte", 25),
                    EligibilityCriterion(CriterionType.GENETIC_MUTATION, "in", ["BRCA1", "BRCA2"], description="BRCA1 or BRCA2 pathogenic variant"),
                ],
                exclusion_criteria=[
                    EligibilityCriterion(CriterionType.PRIOR_DIAGNOSIS, "eq", "breast_cancer", is_inclusion=False),
                ],
            ),
            ClinicalTrial(
                nct_id="NCT_DENSE_004",
                title="Contrast-Enhanced Mammography for Dense Breasts",
                brief_summary="Comparing CEM vs tomosynthesis for supplemental screening in dense breast tissue.",
                phase=TrialPhase.PHASE_3,
                status=TrialStatus.RECRUITING,
                sponsor="Academic Medical Center",
                conditions=["Dense Breasts", "Supplemental Screening"],
                interventions=["Contrast-Enhanced Mammography", "Digital Breast Tomosynthesis"],
                inclusion_criteria=[
                    EligibilityCriterion(CriterionType.AGE_RANGE, "gte", 40),
                    EligibilityCriterion(CriterionType.AGE_RANGE, "lte", 74),
                    EligibilityCriterion(CriterionType.BREAST_DENSITY, "in", ["c", "d"], description="Heterogeneously or extremely dense"),
                ],
            ),
        ]
        self.trials.extend(screening_trials)

    def _get_patient_value(
        self, patient: PatientProfile, criterion: EligibilityCriterion
    ) -> Any:
        mapping: dict[CriterionType, Any] = {
            CriterionType.AGE_RANGE: patient.age,
            CriterionType.GENDER: patient.gender,
            CriterionType.RISK_SCORE: (
                patient.risk_lifetime
                if criterion.value and isinstance(criterion.value, float) and criterion.value >= 0.10
                else patient.risk_5year
            ),
            CriterionType.BREAST_DENSITY: patient.breast_density,
            CriterionType.MENOPAUSAL_STATUS: patient.menopausal_status,
        }

        if criterion.criterion_type in mapping:
            return mapping[criterion.criterion_type]

        if criterion.criterion_type == CriterionType.GENETIC_MUTATION:
            for mutation in patient.genetic_mutations:
                if isinstance(criterion.value, list) and mutation in criterion.value:
                    return mutation
                elif mutation == criterion.value:
                    return mutation
            return None

        if criterion.criterion_type == CriterionType.PRIOR_DIAGNOSIS:
            for dx in patient.prior_diagnoses:
                if isinstance(criterion.value, list) and dx in criterion.value:
                    return dx
                elif dx == criterion.value:
                    return dx
            return None

        if criterion.criterion_type == CriterionType.COMORBIDITY:
            for c in patient.comorbidities:
                if isinstance(criterion.value, list) and c in criterion.value:
                    return c
                elif c == criterion.value:
                    return c
            return None

        if criterion.criterion_type == CriterionType.MEDICATION:
            for med in patient.current_medications:
                if isinstance(criterion.value, list) and med in criterion.value:
                    return med
                elif med == criterion.value:
                    return med
            return None

        return None

    def match_patient(self, patient: PatientProfile) -> list[MatchResult]:
        """Match a patient against all available trials."""
        results: list[MatchResult] = []

        for trial in self.trials:
            if trial.status not in (TrialStatus.RECRUITING, TrialStatus.NOT_YET_RECRUITING):
                continue

            met_inc: list[str] = []
            unmet_inc: list[str] = []
            triggered_exc: list[str] = []
            unevaluated: list[str] = []

            # Evaluate inclusion criteria
            for criterion in trial.inclusion_criteria:
                val = self._get_patient_value(patient, criterion)
                if val is None:
                    unevaluated.append(criterion.description or str(criterion.criterion_type.value))
                elif criterion.evaluate(val):
                    met_inc.append(criterion.description or str(criterion.criterion_type.value))
                else:
                    unmet_inc.append(criterion.description or str(criterion.criterion_type.value))

            # Evaluate exclusion criteria
            for criterion in trial.exclusion_criteria:
                val = self._get_patient_value(patient, criterion)
                if val is not None and criterion.evaluate(val):
                    triggered_exc.append(criterion.description or str(criterion.criterion_type.value))

            # Calculate match score
            total_inc = len(trial.inclusion_criteria)
            score = len(met_inc) / total_inc if total_inc > 0 else 1.0
            if triggered_exc:
                score = 0.0
            if unmet_inc:
                score *= 0.5

            recommendation = ""
            if score >= 0.8 and not triggered_exc and not unmet_inc:
                recommendation = "Highly eligible — consider referral"
            elif score >= 0.5 and not triggered_exc:
                recommendation = "Potentially eligible — verify missing criteria"
            elif triggered_exc:
                recommendation = "Ineligible — exclusion criteria met"
            else:
                recommendation = "Ineligible — inclusion criteria not met"

            results.append(MatchResult(
                trial=trial,
                match_score=score,
                met_inclusion=met_inc,
                unmet_inclusion=unmet_inc,
                triggered_exclusion=triggered_exc,
                unevaluated=unevaluated,
                recommendation=recommendation,
            ))

        results.sort(key=lambda r: r.match_score, reverse=True)
        return results

    def find_best_matches(
        self, patient: PatientProfile, min_score: float = 0.5, max_results: int = 10
    ) -> list[MatchResult]:
        all_matches = self.match_patient(patient)
        return [m for m in all_matches if m.match_score >= min_score][:max_results]
