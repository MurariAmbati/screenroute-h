# made by murari ambati
"""GraphQL Gateway for ScreenRoute.

Provides a GraphQL API layer alongside REST, supporting flexible queries
for clinical dashboards, research tools, and mobile applications.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import date, datetime
from enum import Enum
from typing import Any


# --- Schema type definitions ---

class RiskLevel(str, Enum):
    LOW = "LOW"
    AVERAGE = "AVERAGE"
    INTERMEDIATE = "INTERMEDIATE"
    HIGH = "HIGH"
    VERY_HIGH = "VERY_HIGH"


class ScreeningModality(str, Enum):
    MAMMOGRAM = "MAMMOGRAM"
    DBT = "DBT"
    MRI = "MRI"
    ULTRASOUND = "ULTRASOUND"
    CEM = "CEM"


class DensityCategory(str, Enum):
    A = "A"  # almost entirely fatty
    B = "B"  # scattered fibroglandular
    C = "C"  # heterogeneously dense
    D = "D"  # extremely dense


@dataclass
class PatientType:
    id: str
    age: int
    gender: str
    risk_level: RiskLevel
    density_category: DensityCategory | None = None
    risk_5year: float = 0.0
    risk_lifetime: float = 0.0
    genetic_mutations: list[str] = field(default_factory=list)
    screening_history: list["ScreeningEventType"] = field(default_factory=list)
    recommended_policy: "PolicyType | None" = None


@dataclass
class ScreeningEventType:
    id: str
    date: str
    modality: ScreeningModality
    bi_rads: int | None = None
    finding: str | None = None
    follow_up_required: bool = False


@dataclass
class PolicyType:
    id: str
    name: str
    interval_months: int
    modalities: list[ScreeningModality]
    start_age: int
    stop_age: int
    supplemental_for_dense: bool = False
    risk_reduction_pct: float = 0.0


@dataclass
class RiskAssessmentType:
    patient_id: str
    model: str  # "gail", "tyrer_cuzick", "hybrid_ml"
    risk_1year: float
    risk_5year: float
    risk_lifetime: float
    confidence_interval: tuple[float, float] = (0.0, 1.0)
    modality_importance: dict[str, float] = field(default_factory=dict)
    assessed_at: str = ""


@dataclass
class PopulationMetricsType:
    total_patients: int
    screened_last_year: int
    screening_rate: float
    detection_rate_per_1000: float
    recall_rate: float
    cancer_detection_by_stage: dict[str, int] = field(default_factory=dict)
    equity_metrics: dict[str, float] = field(default_factory=dict)


@dataclass
class TrialMatchType:
    trial_id: str
    title: str
    match_score: float
    status: str
    phase: str
    recommendation: str


# --- Resolvers ---

class PatientResolver:
    """Resolve patient queries from database/services."""

    def __init__(self, patient_service: Any = None, risk_service: Any = None):
        self.patient_service = patient_service
        self.risk_service = risk_service

    async def get_patient(self, patient_id: str) -> PatientType | None:
        """Resolve a single patient by ID."""
        if self.patient_service is None:
            return None
        patient_data = await self.patient_service.get_by_id(patient_id)
        if patient_data is None:
            return None
        return self._map_patient(patient_data)

    async def search_patients(
        self,
        risk_level: RiskLevel | None = None,
        density: DensityCategory | None = None,
        age_min: int | None = None,
        age_max: int | None = None,
        limit: int = 20,
        offset: int = 0,
    ) -> list[PatientType]:
        """Search patients with filters."""
        if self.patient_service is None:
            return []
        filters = {}
        if risk_level:
            filters["risk_level"] = risk_level.value
        if density:
            filters["density_category"] = density.value
        if age_min:
            filters["age_min"] = age_min
        if age_max:
            filters["age_max"] = age_max

        results = await self.patient_service.search(
            filters=filters, limit=limit, offset=offset
        )
        return [self._map_patient(r) for r in results]

    def _map_patient(self, data: dict[str, Any]) -> PatientType:
        return PatientType(
            id=data["id"],
            age=data.get("age", 0),
            gender=data.get("gender", ""),
            risk_level=RiskLevel(data.get("risk_level", "AVERAGE")),
            density_category=DensityCategory(data["density"]) if data.get("density") else None,
            risk_5year=data.get("risk_5year", 0.0),
            risk_lifetime=data.get("risk_lifetime", 0.0),
            genetic_mutations=data.get("genetic_mutations", []),
        )


class RiskResolver:
    """Resolve risk assessment queries."""

    def __init__(self, risk_service: Any = None):
        self.risk_service = risk_service

    async def assess_risk(
        self,
        patient_id: str,
        models: list[str] | None = None,
    ) -> list[RiskAssessmentType]:
        """Compute risk assessment for a patient."""
        if self.risk_service is None:
            return []
        models = models or ["hybrid_ml"]
        results = []
        for model in models:
            assessment = await self.risk_service.compute(patient_id, model)
            if assessment:
                results.append(RiskAssessmentType(
                    patient_id=patient_id,
                    model=model,
                    risk_1year=assessment.get("risk_1year", 0.0),
                    risk_5year=assessment.get("risk_5year", 0.0),
                    risk_lifetime=assessment.get("risk_lifetime", 0.0),
                    confidence_interval=tuple(assessment.get("ci", [0.0, 1.0])),
                    modality_importance=assessment.get("modality_importance", {}),
                    assessed_at=datetime.now().isoformat(),
                ))
        return results


class PolicyResolver:
    """Resolve screening policy recommendations."""

    def __init__(self, policy_service: Any = None):
        self.policy_service = policy_service

    async def recommend_policy(
        self,
        patient_id: str,
        include_alternatives: bool = False,
    ) -> list[PolicyType]:
        if self.policy_service is None:
            return []
        recommendations = await self.policy_service.recommend(
            patient_id, include_alternatives=include_alternatives
        )
        return [
            PolicyType(
                id=r["id"],
                name=r["name"],
                interval_months=r["interval_months"],
                modalities=[ScreeningModality(m) for m in r.get("modalities", ["MAMMOGRAM"])],
                start_age=r.get("start_age", 40),
                stop_age=r.get("stop_age", 75),
                supplemental_for_dense=r.get("supplemental_dense", False),
                risk_reduction_pct=r.get("risk_reduction_pct", 0.0),
            )
            for r in recommendations
        ]


# --- Schema Definition (SDL-like) ---

GRAPHQL_SCHEMA_SDL = """
type Query {
    patient(id: ID!): Patient
    searchPatients(
        riskLevel: RiskLevel
        density: DensityCategory
        ageMin: Int
        ageMax: Int
        limit: Int = 20
        offset: Int = 0
    ): [Patient!]!

    riskAssessment(patientId: ID!, models: [String!]): [RiskAssessment!]!

    recommendedPolicy(patientId: ID!, includeAlternatives: Boolean = false): [Policy!]!

    populationMetrics(timeRange: String): PopulationMetrics!

    trialMatches(patientId: ID!, minScore: Float = 0.5): [TrialMatch!]!
}

type Mutation {
    recordScreeningEvent(input: ScreeningEventInput!): ScreeningEvent!
    updatePatientRiskFactors(patientId: ID!, input: RiskFactorsInput!): Patient!
    requestSecondOpinion(patientId: ID!, reason: String!): SecondOpinionRequest!
}

type Subscription {
    riskScoreUpdated(patientId: ID!): RiskAssessment!
    screeningDue(clinicianId: ID!): [Patient!]!
    guidelineChanged: GuidelineUpdate!
}

type Patient {
    id: ID!
    age: Int!
    gender: String!
    riskLevel: RiskLevel!
    densityCategory: DensityCategory
    risk5Year: Float!
    riskLifetime: Float!
    geneticMutations: [String!]!
    screeningHistory: [ScreeningEvent!]!
    recommendedPolicy: Policy
    trialMatches: [TrialMatch!]!
    riskAssessments: [RiskAssessment!]!
}

type ScreeningEvent {
    id: ID!
    date: String!
    modality: ScreeningModality!
    biRads: Int
    finding: String
    followUpRequired: Boolean!
}

type Policy {
    id: ID!
    name: String!
    intervalMonths: Int!
    modalities: [ScreeningModality!]!
    startAge: Int!
    stopAge: Int!
    supplementalForDense: Boolean!
    riskReductionPct: Float!
}

type RiskAssessment {
    patientId: ID!
    model: String!
    risk1Year: Float!
    risk5Year: Float!
    riskLifetime: Float!
    confidenceInterval: [Float!]!
    modalityImportance: JSON
    assessedAt: String!
}

type PopulationMetrics {
    totalPatients: Int!
    screenedLastYear: Int!
    screeningRate: Float!
    detectionRatePer1000: Float!
    recallRate: Float!
    cancerDetectionByStage: JSON!
    equityMetrics: JSON!
}

type TrialMatch {
    trialId: ID!
    title: String!
    matchScore: Float!
    status: String!
    phase: String!
    recommendation: String!
}

enum RiskLevel { LOW AVERAGE INTERMEDIATE HIGH VERY_HIGH }
enum DensityCategory { A B C D }
enum ScreeningModality { MAMMOGRAM DBT MRI ULTRASOUND CEM }

input ScreeningEventInput {
    patientId: ID!
    date: String!
    modality: ScreeningModality!
    biRads: Int
    finding: String
}

input RiskFactorsInput {
    bmi: Float
    familyHistory: Boolean
    geneticMutations: [String!]
    breastDensity: DensityCategory
    hormoneUse: Boolean
}
"""


class GraphQLGateway:
    """GraphQL gateway orchestrating resolvers and schema."""

    def __init__(
        self,
        patient_service: Any = None,
        risk_service: Any = None,
        policy_service: Any = None,
    ):
        self.patient_resolver = PatientResolver(patient_service, risk_service)
        self.risk_resolver = RiskResolver(risk_service)
        self.policy_resolver = PolicyResolver(policy_service)
        self.schema_sdl = GRAPHQL_SCHEMA_SDL

    async def execute(
        self, query: str, variables: dict[str, Any] | None = None
    ) -> dict[str, Any]:
        """Execute a GraphQL query (simplified — in production use graphql-core)."""
        # This is a structural placeholder. In production, this would use
        # graphql-core-3 or Strawberry to actually parse and execute.
        return {
            "data": None,
            "errors": [{"message": "Full GraphQL execution requires graphql-core library"}],
        }
