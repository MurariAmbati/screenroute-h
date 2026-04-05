# made by murari ambati
"""FHIR resource mappers: convert between internal domain models and FHIR R4."""

from __future__ import annotations

from datetime import date, datetime
from typing import Any

from .resources import (
    PatientResource, PatientName,
    ObservationResource,
    RiskAssessmentResource, RiskAssessmentPrediction,
    DiagnosticReportResource,
    ImagingStudyResource,
    ServiceRequestResource,
    CarePlanResource,
    FHIRCodeableConcept, FHIRCoding, FHIRReference, FHIRPeriod, FHIRQuantity,
    Gender,
)


class PatientMapper:
    """Map between internal patient data and FHIR Patient resource."""

    BREAST_DENSITY_CODES = {
        1: ("C0860988", "Almost entirely fatty"),
        2: ("C0860989", "Scattered fibroglandular"),
        3: ("C0860990", "Heterogeneously dense"),
        4: ("C0860991", "Extremely dense"),
    }

    @staticmethod
    def to_fhir(patient_data: dict[str, Any]) -> PatientResource:
        """Convert internal patient dict to FHIR Patient resource."""
        return PatientResource(
            id=str(patient_data.get("id", "")),
            name=[PatientName(
                family=patient_data.get("last_name", "Unknown"),
                given=[patient_data.get("first_name", "")],
            )],
            gender=Gender(patient_data.get("gender", "female")),
            birthDate=patient_data.get("birth_date"),
        )

    @staticmethod
    def from_fhir(resource: PatientResource) -> dict[str, Any]:
        """Convert FHIR Patient resource to internal patient dict."""
        name = resource.name[0] if resource.name else PatientName(family="Unknown")
        return {
            "id": resource.id,
            "first_name": name.given[0] if name.given else "",
            "last_name": name.family,
            "gender": resource.gender.value,
            "birth_date": resource.birthDate,
            "age": resource.age_at(),
        }


class RiskAssessmentMapper:
    """Map between internal risk data and FHIR RiskAssessment."""

    BREAST_CANCER_CODE = FHIRCodeableConcept(
        coding=[FHIRCoding(
            system="http://snomed.info/sct",
            code="254837009",
            display="Malignant neoplasm of breast",
        )],
    )

    @staticmethod
    def to_fhir(
        patient_ref: str,
        risk_data: dict[str, Any],
        method: str = "ScreenRoute Ensemble",
    ) -> RiskAssessmentResource:
        """Convert internal risk assessment to FHIR RiskAssessment."""
        predictions = []

        if "risk_5y" in risk_data:
            predictions.append(RiskAssessmentPrediction(
                outcome=RiskAssessmentMapper.BREAST_CANCER_CODE,
                probabilityDecimal=risk_data["risk_5y"],
                whenPeriod=FHIRPeriod(
                    start=datetime.now(),
                    end=datetime(datetime.now().year + 5, 1, 1),
                ),
                rationale="5-year breast cancer risk",
            ))

        if "risk_10y" in risk_data:
            predictions.append(RiskAssessmentPrediction(
                outcome=RiskAssessmentMapper.BREAST_CANCER_CODE,
                probabilityDecimal=risk_data["risk_10y"],
                whenPeriod=FHIRPeriod(
                    start=datetime.now(),
                    end=datetime(datetime.now().year + 10, 1, 1),
                ),
                rationale="10-year breast cancer risk",
            ))

        if "lifetime_risk" in risk_data:
            predictions.append(RiskAssessmentPrediction(
                outcome=RiskAssessmentMapper.BREAST_CANCER_CODE,
                probabilityDecimal=risk_data["lifetime_risk"],
                rationale="Lifetime breast cancer risk",
            ))

        return RiskAssessmentResource(
            subject=FHIRReference(reference=f"Patient/{patient_ref}"),
            occurrenceDateTime=datetime.now(),
            method=FHIRCodeableConcept(text=method),
            prediction=predictions,
        )

    @staticmethod
    def from_fhir(resource: RiskAssessmentResource) -> dict[str, Any]:
        """Convert FHIR RiskAssessment to internal risk dict."""
        result: dict[str, Any] = {
            "patient_ref": resource.subject.reference,
            "method": resource.method.text if resource.method else None,
        }
        for pred in resource.prediction:
            if pred.whenPeriod and pred.whenPeriod.end:
                years = (pred.whenPeriod.end.year - datetime.now().year)
                result[f"risk_{years}y"] = pred.probabilityDecimal
            elif pred.rationale and "lifetime" in pred.rationale.lower():
                result["lifetime_risk"] = pred.probabilityDecimal
        return result


class DiagnosticReportMapper:
    """Map between internal mammography reports and FHIR DiagnosticReport."""

    BIRADS_SYSTEM = "http://loinc.org"
    BIRADS_CODES = {
        0: ("BI-RADS 0", "Incomplete"),
        1: ("BI-RADS 1", "Negative"),
        2: ("BI-RADS 2", "Benign"),
        3: ("BI-RADS 3", "Probably Benign"),
        4: ("BI-RADS 4", "Suspicious"),
        5: ("BI-RADS 5", "Highly Suggestive"),
        6: ("BI-RADS 6", "Known Biopsy-Proven"),
    }

    @staticmethod
    def to_fhir(
        patient_ref: str,
        report_data: dict[str, Any],
    ) -> DiagnosticReportResource:
        birads = report_data.get("birads", 0)
        code_display = DiagnosticReportMapper.BIRADS_CODES.get(birads, ("Unknown", "Unknown"))

        return DiagnosticReportResource(
            subject=FHIRReference(reference=f"Patient/{patient_ref}"),
            code=FHIRCodeableConcept(
                coding=[FHIRCoding(
                    system="http://loinc.org",
                    code="24606-6",
                    display="MG Breast Screening",
                )],
            ),
            effectiveDateTime=report_data.get("date"),
            conclusion=report_data.get("narrative", ""),
            conclusionCode=[FHIRCodeableConcept(
                coding=[FHIRCoding(
                    system="http://loinc.org",
                    code=code_display[0],
                    display=code_display[1],
                )],
            )],
        )


class ScreeningPlanMapper:
    """Map between internal screening plan and FHIR CarePlan."""

    @staticmethod
    def to_fhir(
        patient_ref: str,
        plan_data: dict[str, Any],
    ) -> CarePlanResource:
        from .resources import CarePlanActivity

        activities = []
        for action in plan_data.get("actions", []):
            activities.append(CarePlanActivity(detail={
                "code": {"text": action.get("modality", "mammogram")},
                "scheduledPeriod": {
                    "start": action.get("scheduled_date"),
                },
                "description": action.get("rationale", ""),
            }))

        return CarePlanResource(
            subject=FHIRReference(reference=f"Patient/{patient_ref}"),
            category=[FHIRCodeableConcept(text="Breast Cancer Screening Plan")],
            period=FHIRPeriod(
                start=datetime.now(),
                end=plan_data.get("plan_end_date"),
            ),
            activity=activities,
        )
