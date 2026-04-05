# made by murari ambati
"""BCSC (Breast Cancer Surveillance Consortium) data pipeline.

Source: https://www.bcsc-research.org/
Contains: ~2.4M screening mammograms with outcomes, demographics, risk factors.
Used for: Risk model training (BCSC 5-year/10-year model), calibration, population-level validation.
"""

from __future__ import annotations

import csv
import logging
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

logger = logging.getLogger(__name__)


@dataclass
class BCSCRecord:
    """A single BCSC screening record."""
    study_id: str
    age_group: str
    race_ethnicity: str
    bmi_group: str
    first_degree_relatives: int
    prior_biopsies: int
    breast_density: int      # BI-RADS 1-4
    menopausal_status: str
    hrt_use: str
    assessment: int          # BI-RADS assessment 0-5
    cancer_within_1yr: bool
    cancer_within_2yr: bool
    invasive: bool
    dcis: bool


@dataclass
class BCSCPipelineConfig:
    """Configuration for the BCSC ETL pipeline."""
    raw_dir: Path
    processed_dir: Path
    risk_model_file: str = "bcsc_risk_factors.csv"
    outcomes_file: str = "bcsc_outcomes.csv"
    min_followup_months: int = 12
    train_split: float = 0.7
    val_split: float = 0.15
    test_split: float = 0.15


class BCSCPipeline:
    """ETL pipeline for Breast Cancer Surveillance Consortium data."""

    DENSITY_MAP = {1: "almost_entirely_fatty", 2: "scattered", 3: "heterogeneously_dense", 4: "extremely_dense"}
    RACE_MAP = {"1": "white", "2": "black", "3": "asian_pacific", "4": "native_american", "5": "hispanic", "9": "unknown"}

    def __init__(self, config: BCSCPipelineConfig):
        self.config = config
        self.config.processed_dir.mkdir(parents=True, exist_ok=True)

    def extract(self) -> list[dict[str, Any]]:
        """Extract raw BCSC data from CSV files."""
        risk_path = self.config.raw_dir / self.config.risk_model_file
        if not risk_path.exists():
            raise FileNotFoundError(
                f"BCSC risk factors file not found: {risk_path}. "
                "Download from https://www.bcsc-research.org/data/rt after DUA approval."
            )

        records = []
        with open(risk_path, newline="", encoding="utf-8") as f:
            reader = csv.DictReader(f)
            for row in reader:
                records.append(row)

        logger.info("Extracted %d raw BCSC records", len(records))
        return records

    def transform(self, raw_records: list[dict[str, Any]]) -> list[BCSCRecord]:
        """Clean and transform raw BCSC records."""
        transformed = []
        skipped = 0

        for row in raw_records:
            try:
                record = BCSCRecord(
                    study_id=str(row.get("study_id", "")),
                    age_group=self._map_age(row.get("age_group_5_year", "")),
                    race_ethnicity=self.RACE_MAP.get(str(row.get("race_eth", "")), "unknown"),
                    bmi_group=self._map_bmi(row.get("bmi_group", "")),
                    first_degree_relatives=int(row.get("first_degree_relatives_with_bc", 0)),
                    prior_biopsies=int(row.get("count_prior_biopsies", 0)),
                    breast_density=int(row.get("birad_breast_density", 0)),
                    menopausal_status=self._map_menopause(row.get("menopause", "")),
                    hrt_use=row.get("hrt_use", "unknown"),
                    assessment=int(row.get("birad_assessment", 0)),
                    cancer_within_1yr=row.get("cancer_1yr", "0") == "1",
                    cancer_within_2yr=row.get("cancer_2yr", "0") == "1",
                    invasive=row.get("invasive", "0") == "1",
                    dcis=row.get("dcis", "0") == "1",
                )
                transformed.append(record)
            except (ValueError, KeyError):
                skipped += 1

        logger.info("Transformed %d records, skipped %d", len(transformed), skipped)
        return transformed

    def load(self, records: list[BCSCRecord]) -> Path:
        """Save processed records to parquet-ready format."""
        output_path = self.config.processed_dir / "bcsc_processed.csv"

        with open(output_path, "w", newline="", encoding="utf-8") as f:
            if records:
                writer = csv.DictWriter(f, fieldnames=list(records[0].__dict__.keys()))
                writer.writeheader()
                for rec in records:
                    writer.writerow(rec.__dict__)

        logger.info("Saved %d processed records to %s", len(records), output_path)
        return output_path

    def run(self) -> Path:
        """Execute the full ETL pipeline."""
        raw = self.extract()
        transformed = self.transform(raw)
        return self.load(transformed)

    @staticmethod
    def _map_age(val: str) -> str:
        mapping = {"1": "35-39", "2": "40-44", "3": "45-49", "4": "50-54",
                   "5": "55-59", "6": "60-64", "7": "65-69", "8": "70-74", "9": "75-79", "10": "80-84"}
        return mapping.get(str(val), "unknown")

    @staticmethod
    def _map_bmi(val: str) -> str:
        mapping = {"1": "10-24.99", "2": "25-29.99", "3": "30-34.99", "4": "35+"}
        return mapping.get(str(val), "unknown")

    @staticmethod
    def _map_menopause(val: str) -> str:
        mapping = {"1": "pre", "2": "peri", "3": "post", "9": "unknown"}
        return mapping.get(str(val), "unknown")
