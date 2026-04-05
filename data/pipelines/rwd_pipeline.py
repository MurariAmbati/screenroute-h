# made by murari ambati
"""Advanced Data Pipeline for real-world data (RWD) processing.

ETL pipeline for ingesting, cleaning, harmonizing and transforming
real-world breast cancer screening data from heterogeneous sources.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from datetime import date, datetime
from enum import Enum
from typing import Any, Callable


class DataSource(str, Enum):
    EHR = "ehr"
    CLAIMS = "claims"
    REGISTRY = "registry"
    IMAGING_PACS = "imaging_pacs"
    LAB_RESULTS = "lab_results"
    GENETIC_LAB = "genetic_lab"
    PATIENT_REPORTED = "patient_reported"


class QualityFlag(str, Enum):
    VALID = "valid"
    MISSING = "missing"
    OUT_OF_RANGE = "out_of_range"
    INCONSISTENT = "inconsistent"
    IMPUTED = "imputed"
    DUPLICATE = "duplicate"


@dataclass
class DataQualityReport:
    total_records: int
    valid_records: int
    completeness: dict[str, float] = field(default_factory=dict)
    quality_flags: dict[str, int] = field(default_factory=dict)
    anomalies: list[dict[str, Any]] = field(default_factory=list)
    field_statistics: dict[str, dict[str, float]] = field(default_factory=dict)


@dataclass
class FieldMapping:
    source_field: str
    target_field: str
    transform: Callable[[Any], Any] | None = None
    required: bool = False
    default: Any = None


class DataCleaner:
    """Rule-based data cleaning for clinical screening data."""

    def __init__(self):
        self.cleaning_rules: list[Callable[[dict[str, Any]], dict[str, Any]]] = [
            self._normalize_names,
            self._validate_age,
            self._standardize_density,
            self._validate_bi_rads,
            self._normalize_race_ethnicity,
            self._standardize_dates,
            self._validate_risk_scores,
        ]

    def clean(self, record: dict[str, Any]) -> tuple[dict[str, Any], list[QualityFlag]]:
        flags: list[QualityFlag] = []
        cleaned = dict(record)
        for rule in self.cleaning_rules:
            try:
                cleaned = rule(cleaned)
            except ValueError as e:
                flags.append(QualityFlag.INCONSISTENT)
        return cleaned, flags

    def _normalize_names(self, record: dict[str, Any]) -> dict[str, Any]:
        for field_name in ["first_name", "last_name"]:
            if field_name in record and isinstance(record[field_name], str):
                record[field_name] = record[field_name].strip().title()
        return record

    def _validate_age(self, record: dict[str, Any]) -> dict[str, Any]:
        age = record.get("age")
        if age is not None:
            age = int(age)
            if age < 18 or age > 120:
                record["_quality_age"] = QualityFlag.OUT_OF_RANGE
            record["age"] = age
        return record

    def _standardize_density(self, record: dict[str, Any]) -> dict[str, Any]:
        density = record.get("breast_density", "")
        density_map = {
            "almost entirely fatty": "a", "fatty": "a", "1": "a", "a": "a",
            "scattered": "b", "scattered fibroglandular": "b", "2": "b", "b": "b",
            "heterogeneously dense": "c", "heterogeneous": "c", "3": "c", "c": "c",
            "extremely dense": "d", "extreme": "d", "4": "d", "d": "d",
        }
        if isinstance(density, str):
            record["breast_density"] = density_map.get(density.lower().strip(), density)
        return record

    def _validate_bi_rads(self, record: dict[str, Any]) -> dict[str, Any]:
        birads = record.get("bi_rads")
        if birads is not None:
            birads = int(birads)
            if birads < 0 or birads > 6:
                record["_quality_birads"] = QualityFlag.OUT_OF_RANGE
            record["bi_rads"] = birads
        return record

    def _normalize_race_ethnicity(self, record: dict[str, Any]) -> dict[str, Any]:
        race_map = {
            "white": "white", "caucasian": "white", "w": "white",
            "black": "black", "african american": "black", "aa": "black", "b": "black",
            "asian": "asian", "a": "asian",
            "hispanic": "hispanic", "latino": "hispanic", "latina": "hispanic", "h": "hispanic",
            "native american": "ai_an", "american indian": "ai_an",
            "pacific islander": "nhpi", "native hawaiian": "nhpi",
        }
        race = record.get("race", "")
        if isinstance(race, str):
            record["race"] = race_map.get(race.lower().strip(), "other")
        return record

    def _standardize_dates(self, record: dict[str, Any]) -> dict[str, Any]:
        date_fields = ["exam_date", "birth_date", "diagnosis_date"]
        for field_name in date_fields:
            val = record.get(field_name)
            if isinstance(val, str):
                for fmt in ["%Y-%m-%d", "%m/%d/%Y", "%d-%m-%Y", "%Y%m%d"]:
                    try:
                        record[field_name] = datetime.strptime(val, fmt).date().isoformat()
                        break
                    except ValueError:
                        continue
        return record

    def _validate_risk_scores(self, record: dict[str, Any]) -> dict[str, Any]:
        for risk_field in ["risk_5year", "risk_lifetime"]:
            val = record.get(risk_field)
            if val is not None:
                val = float(val)
                if val < 0 or val > 1:
                    record[f"_quality_{risk_field}"] = QualityFlag.OUT_OF_RANGE
                record[risk_field] = val
        return record


class DataHarmonizer:
    """Harmonize data from different source systems into common schema."""

    def __init__(self):
        self.source_mappings: dict[DataSource, list[FieldMapping]] = {
            DataSource.EHR: [
                FieldMapping("pt_id", "patient_id"),
                FieldMapping("pt_age", "age", lambda v: int(v)),
                FieldMapping("pt_sex", "gender"),
                FieldMapping("birads_score", "bi_rads", lambda v: int(v)),
                FieldMapping("breast_density_cat", "breast_density"),
                FieldMapping("exam_dt", "exam_date"),
                FieldMapping("modality_cd", "modality"),
            ],
            DataSource.CLAIMS: [
                FieldMapping("member_id", "patient_id"),
                FieldMapping("age_at_service", "age", lambda v: int(v)),
                FieldMapping("sex_cd", "gender", lambda v: "female" if v in ("F", "2") else "male"),
                FieldMapping("proc_cd", "procedure_code"),
                FieldMapping("svc_dt", "exam_date"),
                FieldMapping("dx_cd", "diagnosis_code"),
            ],
            DataSource.REGISTRY: [
                FieldMapping("registry_id", "patient_id"),
                FieldMapping("age_dx", "age_at_diagnosis", lambda v: int(v)),
                FieldMapping("laterality", "laterality"),
                FieldMapping("histology", "histology_code"),
                FieldMapping("stage", "cancer_stage"),
                FieldMapping("er_status", "er_positive", lambda v: v in ("P", "+", "positive")),
                FieldMapping("pr_status", "pr_positive", lambda v: v in ("P", "+", "positive")),
                FieldMapping("her2_status", "her2_positive", lambda v: v in ("P", "+", "positive")),
            ],
        }

    def harmonize(
        self, records: list[dict[str, Any]], source: DataSource
    ) -> list[dict[str, Any]]:
        """Map source records to common schema."""
        mappings = self.source_mappings.get(source, [])
        if not mappings:
            return records

        harmonized = []
        for record in records:
            mapped: dict[str, Any] = {"_source": source.value}
            for m in mappings:
                val = record.get(m.source_field)
                if val is None:
                    if m.required:
                        continue
                    val = m.default
                elif m.transform:
                    try:
                        val = m.transform(val)
                    except (ValueError, TypeError):
                        val = m.default
                mapped[m.target_field] = val
            harmonized.append(mapped)

        return harmonized


class MissingDataImputer:
    """Impute missing values using clinical heuristics."""

    def __init__(self):
        self.imputation_rules: dict[str, Callable] = {
            "breast_density": self._impute_density,
            "menopausal_status": self._impute_menopausal,
            "risk_5year": self._impute_risk,
        }

    def impute(self, record: dict[str, Any]) -> tuple[dict[str, Any], list[str]]:
        imputed_fields: list[str] = []
        for field_name, rule in self.imputation_rules.items():
            if record.get(field_name) is None:
                val = rule(record)
                if val is not None:
                    record[field_name] = val
                    imputed_fields.append(field_name)
        return record, imputed_fields

    def _impute_density(self, record: dict[str, Any]) -> str | None:
        age = record.get("age")
        if age is None:
            return None
        if age < 40:
            return "c"
        elif age < 55:
            return "b"
        return "b"

    def _impute_menopausal(self, record: dict[str, Any]) -> str | None:
        age = record.get("age")
        if age is None:
            return None
        return "postmenopausal" if age >= 52 else "premenopausal"

    def _impute_risk(self, record: dict[str, Any]) -> float | None:
        age = record.get("age")
        if age is None:
            return None
        # Age-based population average
        return 0.005 + 0.0003 * max(0, age - 30)


class RealWorldDataPipeline:
    """End-to-end ETL pipeline for real-world screening data."""

    def __init__(self):
        self.cleaner = DataCleaner()
        self.harmonizer = DataHarmonizer()
        self.imputer = MissingDataImputer()

    def process(
        self,
        records: list[dict[str, Any]],
        source: DataSource,
    ) -> tuple[list[dict[str, Any]], DataQualityReport]:
        """Process raw records through the full pipeline."""
        # Step 1: Harmonize
        harmonized = self.harmonizer.harmonize(records, source)

        # Step 2: Clean
        cleaned_records = []
        all_flags: dict[str, int] = {}
        for record in harmonized:
            cleaned, flags = self.cleaner.clean(record)
            for flag in flags:
                all_flags[flag.value] = all_flags.get(flag.value, 0) + 1
            cleaned_records.append(cleaned)

        # Step 3: Impute
        imputed_records = []
        imputed_counts: dict[str, int] = {}
        for record in cleaned_records:
            imputed, fields = self.imputer.impute(record)
            for f in fields:
                imputed_counts[f] = imputed_counts.get(f, 0) + 1
            imputed_records.append(imputed)

        # Step 4: Deduplicate
        deduped = self._deduplicate(imputed_records)

        # Build quality report
        report = self._build_quality_report(deduped, all_flags, imputed_counts)

        return deduped, report

    def _deduplicate(self, records: list[dict[str, Any]]) -> list[dict[str, Any]]:
        """Simple deduplication by patient_id + exam_date."""
        seen: set[str] = set()
        unique = []
        for record in records:
            key = f"{record.get('patient_id')}_{record.get('exam_date')}"
            if key not in seen:
                seen.add(key)
                unique.append(record)
        return unique

    def _build_quality_report(
        self,
        records: list[dict[str, Any]],
        flags: dict[str, int],
        imputed: dict[str, int],
    ) -> DataQualityReport:
        n = len(records)
        # Completeness per field
        all_fields = set()
        for r in records:
            all_fields.update(k for k in r.keys() if not k.startswith("_"))

        completeness = {}
        for f in all_fields:
            present = sum(1 for r in records if r.get(f) is not None)
            completeness[f] = present / n if n > 0 else 0

        return DataQualityReport(
            total_records=n,
            valid_records=n - sum(flags.values()),
            completeness=completeness,
            quality_flags=flags,
            field_statistics={
                "imputed_counts": {k: float(v) for k, v in imputed.items()},
            },
        )
