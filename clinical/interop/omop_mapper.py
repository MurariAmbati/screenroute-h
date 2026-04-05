# made by murari ambati
"""OMOP Common Data Model Mapper.

Maps ScreenRoute internal data models to the OMOP CDM v5.4 standard,
enabling interoperability with OHDSI tools and federated research networks.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import date, datetime
from enum import Enum
from typing import Any


class OmopDomain(str, Enum):
    CONDITION = "Condition"
    PROCEDURE = "Procedure"
    MEASUREMENT = "Measurement"
    OBSERVATION = "Observation"
    DRUG = "Drug"
    DEVICE = "Device"
    SPECIMEN = "Specimen"
    NOTE = "Note"


class OmopVocabulary(str, Enum):
    SNOMED = "SNOMED"
    LOINC = "LOINC"
    RXNORM = "RxNorm"
    ICD10CM = "ICD10CM"
    CPT4 = "CPT4"
    HCPCS = "HCPCS"
    NDC = "NDC"


@dataclass
class ConceptMapping:
    source_code: str
    source_vocabulary: str
    target_concept_id: int
    target_concept_name: str
    target_vocabulary: OmopVocabulary
    target_domain: OmopDomain
    mapping_type: str = "MAPS_TO"


# Standard concept IDs for breast cancer screening domain
BREAST_CANCER_CONCEPTS = {
    # Conditions
    "breast_cancer": ConceptMapping("C50", "ICD10CM", 4112853, "Malignant neoplasm of breast", OmopVocabulary.SNOMED, OmopDomain.CONDITION),
    "dcis": ConceptMapping("D05", "ICD10CM", 4188544, "Carcinoma in situ of breast", OmopVocabulary.SNOMED, OmopDomain.CONDITION),
    "high_risk": ConceptMapping("Z15.01", "ICD10CM", 4195232, "Genetic susceptibility to malignant neoplasm of breast", OmopVocabulary.SNOMED, OmopDomain.CONDITION),
    "dense_breasts": ConceptMapping("N63", "ICD10CM", 4021780, "Dense breast tissue", OmopVocabulary.SNOMED, OmopDomain.CONDITION),
    "family_history": ConceptMapping("Z80.3", "ICD10CM", 4167217, "Family history of malignant neoplasm of breast", OmopVocabulary.SNOMED, OmopDomain.OBSERVATION),

    # Procedures
    "mammogram": ConceptMapping("77067", "CPT4", 4324693, "Screening mammography", OmopVocabulary.SNOMED, OmopDomain.PROCEDURE),
    "breast_mri": ConceptMapping("77048", "CPT4", 4013636, "Magnetic resonance imaging of breast", OmopVocabulary.SNOMED, OmopDomain.PROCEDURE),
    "breast_ultrasound": ConceptMapping("76641", "CPT4", 4060981, "Ultrasonography of breast", OmopVocabulary.SNOMED, OmopDomain.PROCEDURE),
    "breast_biopsy": ConceptMapping("19081", "CPT4", 4321524, "Biopsy of breast", OmopVocabulary.SNOMED, OmopDomain.PROCEDURE),
    "dbt": ConceptMapping("77063", "CPT4", 4324693, "Digital breast tomosynthesis", OmopVocabulary.SNOMED, OmopDomain.PROCEDURE),

    # Measurements
    "bi_rads": ConceptMapping("36577-7", "LOINC", 3004410, "BI-RADS assessment", OmopVocabulary.LOINC, OmopDomain.MEASUREMENT),
    "breast_density": ConceptMapping("LP267780-7", "LOINC", 3021962, "Breast tissue density", OmopVocabulary.LOINC, OmopDomain.MEASUREMENT),
    "gail_risk": ConceptMapping("CUSTOM_GAIL", "ScreenRoute", 0, "Gail Model 5-year risk", OmopVocabulary.LOINC, OmopDomain.MEASUREMENT),
    "tyrer_cuzick_risk": ConceptMapping("CUSTOM_TC", "ScreenRoute", 0, "Tyrer-Cuzick lifetime risk", OmopVocabulary.LOINC, OmopDomain.MEASUREMENT),

    # Drugs
    "tamoxifen": ConceptMapping("10324", "RxNorm", 1310149, "Tamoxifen", OmopVocabulary.RXNORM, OmopDomain.DRUG),
    "raloxifene": ConceptMapping("70047", "RxNorm", 1506270, "Raloxifene", OmopVocabulary.RXNORM, OmopDomain.DRUG),
    "exemestane": ConceptMapping("258494", "RxNorm", 1361580, "Exemestane", OmopVocabulary.RXNORM, OmopDomain.DRUG),
    "anastrozole": ConceptMapping("84857", "RxNorm", 1325631, "Anastrozole", OmopVocabulary.RXNORM, OmopDomain.DRUG),

    # Observations
    "brca1_mutation": ConceptMapping("21636", "HGNC", 4169883, "BRCA1 gene mutation", OmopVocabulary.SNOMED, OmopDomain.OBSERVATION),
    "brca2_mutation": ConceptMapping("1101", "HGNC", 4169884, "BRCA2 gene mutation", OmopVocabulary.SNOMED, OmopDomain.OBSERVATION),
}


@dataclass
class OmopPerson:
    person_id: int
    gender_concept_id: int
    year_of_birth: int
    month_of_birth: int | None = None
    day_of_birth: int | None = None
    race_concept_id: int = 0
    ethnicity_concept_id: int = 0
    location_id: int | None = None
    person_source_value: str = ""


@dataclass
class OmopConditionOccurrence:
    condition_occurrence_id: int
    person_id: int
    condition_concept_id: int
    condition_start_date: date
    condition_end_date: date | None = None
    condition_type_concept_id: int = 32817  # EHR
    condition_source_value: str = ""


@dataclass
class OmopProcedureOccurrence:
    procedure_occurrence_id: int
    person_id: int
    procedure_concept_id: int
    procedure_date: date
    procedure_type_concept_id: int = 32817
    procedure_source_value: str = ""
    modifier_concept_id: int = 0
    quantity: int = 1


@dataclass
class OmopMeasurement:
    measurement_id: int
    person_id: int
    measurement_concept_id: int
    measurement_date: date
    measurement_type_concept_id: int = 32817
    value_as_number: float | None = None
    value_as_concept_id: int | None = None
    unit_concept_id: int = 0
    measurement_source_value: str = ""


@dataclass
class OmopDrugExposure:
    drug_exposure_id: int
    person_id: int
    drug_concept_id: int
    drug_exposure_start_date: date
    drug_exposure_end_date: date | None = None
    drug_type_concept_id: int = 32817
    quantity: float | None = None
    days_supply: int | None = None
    dose_unit_concept_id: int = 0
    drug_source_value: str = ""


@dataclass
class OmopObservation:
    observation_id: int
    person_id: int
    observation_concept_id: int
    observation_date: date
    observation_type_concept_id: int = 32817
    value_as_string: str | None = None
    value_as_number: float | None = None
    observation_source_value: str = ""


class OmopCDMMapper:
    """Transform ScreenRoute data into OMOP CDM tables."""

    def __init__(self):
        self._id_counter = 0
        self.concept_cache = BREAST_CANCER_CONCEPTS

    def _next_id(self) -> int:
        self._id_counter += 1
        return self._id_counter

    def map_patient(self, patient_data: dict[str, Any]) -> OmopPerson:
        gender_map = {"female": 8532, "male": 8507, "other": 0}
        race_map = {
            "white": 8527, "black": 8516, "asian": 8515,
            "hispanic": 38003563, "ai_an": 8657, "nhpi": 8557,
        }

        dob = patient_data.get("date_of_birth")
        year = dob.year if isinstance(dob, (date, datetime)) else patient_data.get("birth_year", 1970)
        month = dob.month if isinstance(dob, (date, datetime)) else None
        day = dob.day if isinstance(dob, (date, datetime)) else None

        return OmopPerson(
            person_id=self._next_id(),
            gender_concept_id=gender_map.get(patient_data.get("gender", ""), 0),
            year_of_birth=year,
            month_of_birth=month,
            day_of_birth=day,
            race_concept_id=race_map.get(patient_data.get("race", ""), 0),
            ethnicity_concept_id=38003563 if patient_data.get("ethnicity") == "hispanic" else 38003564,
            person_source_value=patient_data.get("patient_id", ""),
        )

    def map_screening_event(
        self, person_id: int, event: dict[str, Any]
    ) -> OmopProcedureOccurrence:
        modality = event.get("modality", "mammogram")
        concept = self.concept_cache.get(modality)

        return OmopProcedureOccurrence(
            procedure_occurrence_id=self._next_id(),
            person_id=person_id,
            procedure_concept_id=concept.target_concept_id if concept else 0,
            procedure_date=event.get("date", date.today()),
            procedure_source_value=modality,
        )

    def map_risk_assessment(
        self, person_id: int, risk_data: dict[str, Any]
    ) -> list[OmopMeasurement]:
        measurements = []

        if "gail_5year" in risk_data:
            measurements.append(OmopMeasurement(
                measurement_id=self._next_id(),
                person_id=person_id,
                measurement_concept_id=0,
                measurement_date=risk_data.get("date", date.today()),
                value_as_number=risk_data["gail_5year"],
                measurement_source_value="gail_5year_risk",
            ))

        if "tyrer_cuzick_lifetime" in risk_data:
            measurements.append(OmopMeasurement(
                measurement_id=self._next_id(),
                person_id=person_id,
                measurement_concept_id=0,
                measurement_date=risk_data.get("date", date.today()),
                value_as_number=risk_data["tyrer_cuzick_lifetime"],
                measurement_source_value="tyrer_cuzick_lifetime_risk",
            ))

        if "bi_rads" in risk_data:
            measurements.append(OmopMeasurement(
                measurement_id=self._next_id(),
                person_id=person_id,
                measurement_concept_id=3004410,
                measurement_date=risk_data.get("date", date.today()),
                value_as_number=float(risk_data["bi_rads"]),
                measurement_source_value="bi_rads",
            ))

        if "breast_density" in risk_data:
            density_concept = {"a": 1, "b": 2, "c": 3, "d": 4}
            measurements.append(OmopMeasurement(
                measurement_id=self._next_id(),
                person_id=person_id,
                measurement_concept_id=3021962,
                measurement_date=risk_data.get("date", date.today()),
                value_as_number=float(density_concept.get(risk_data["breast_density"], 0)),
                measurement_source_value=f"density_{risk_data['breast_density']}",
            ))

        return measurements

    def map_chemoprevention(
        self, person_id: int, drug_data: dict[str, Any]
    ) -> OmopDrugExposure:
        drug_name = drug_data.get("drug", "")
        concept = self.concept_cache.get(drug_name)

        return OmopDrugExposure(
            drug_exposure_id=self._next_id(),
            person_id=person_id,
            drug_concept_id=concept.target_concept_id if concept else 0,
            drug_exposure_start_date=drug_data.get("start_date", date.today()),
            drug_exposure_end_date=drug_data.get("end_date"),
            quantity=drug_data.get("dose_mg"),
            days_supply=drug_data.get("duration_days"),
            drug_source_value=drug_name,
        )

    def map_genetic_finding(
        self, person_id: int, genetic_data: dict[str, Any]
    ) -> OmopObservation:
        gene = genetic_data.get("gene", "")
        concept_key = f"{gene.lower()}_mutation"
        concept = self.concept_cache.get(concept_key)

        return OmopObservation(
            observation_id=self._next_id(),
            person_id=person_id,
            observation_concept_id=concept.target_concept_id if concept else 0,
            observation_date=genetic_data.get("test_date", date.today()),
            value_as_string=genetic_data.get("classification", ""),
            observation_source_value=f"{gene}:{genetic_data.get('variant', '')}",
        )

    def export_cohort(
        self, patients: list[dict[str, Any]]
    ) -> dict[str, list[Any]]:
        """Export a full cohort to OMOP CDM table structures."""
        result: dict[str, list[Any]] = {
            "person": [],
            "condition_occurrence": [],
            "procedure_occurrence": [],
            "measurement": [],
            "drug_exposure": [],
            "observation": [],
        }

        for patient_data in patients:
            person = self.map_patient(patient_data)
            result["person"].append(person)

            for event in patient_data.get("screening_events", []):
                proc = self.map_screening_event(person.person_id, event)
                result["procedure_occurrence"].append(proc)

            for risk in patient_data.get("risk_assessments", []):
                measurements = self.map_risk_assessment(person.person_id, risk)
                result["measurement"].extend(measurements)

            for drug in patient_data.get("medications", []):
                exposure = self.map_chemoprevention(person.person_id, drug)
                result["drug_exposure"].append(exposure)

            for gene in patient_data.get("genetic_tests", []):
                obs = self.map_genetic_finding(person.person_id, gene)
                result["observation"].append(obs)

        return result
