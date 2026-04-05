# made by murari ambati
"""SEER (Surveillance, Epidemiology, and End Results) data pipeline.

Source: https://seer.cancer.gov/
Contains: Population-level cancer incidence, survival, prevalence data from 18 registries.
Used for: Population calibration, natural history model parameters, county-level incidence rates.
"""

from __future__ import annotations

import csv
import json
import logging
from dataclasses import dataclass
from pathlib import Path

logger = logging.getLogger(__name__)


@dataclass
class SEERRecord:
    """A single SEER incidence record for breast cancer."""
    patient_id: str
    age_at_diagnosis: int
    year_of_diagnosis: int
    sex: str
    race: str
    origin: str
    state: str
    county: str
    stage: str           # Localized, Regional, Distant, Unknown
    grade: str
    laterality: str
    histology: str
    er_status: str
    pr_status: str
    her2_status: str
    survival_months: int
    vital_status: str    # Alive, Dead


@dataclass
class SEERPipelineConfig:
    raw_dir: Path
    processed_dir: Path
    incidence_file: str = "BREAST.TXT"
    populations_file: str = "populations.csv"
    year_start: int = 2000
    year_end: int = 2020


class SEERPipeline:
    """ETL pipeline for SEER cancer registry data."""

    STAGE_MAP = {"0": "in_situ", "1": "localized", "2": "regional", "3": "distant", "9": "unknown"}

    def __init__(self, config: SEERPipelineConfig):
        self.config = config
        self.config.processed_dir.mkdir(parents=True, exist_ok=True)

    def extract(self) -> list[dict]:
        """Extract SEER fixed-width format data.

        Note: Actual SEER data requires a signed DUA and comes in fixed-width format.
        This pipeline handles the custom SEER*Stat ASCII export format.
        """
        inc_path = self.config.raw_dir / self.config.incidence_file
        if not inc_path.exists():
            raise FileNotFoundError(
                f"SEER data not found: {inc_path}. "
                "Download requires approved DUA from https://seer.cancer.gov/data/access.html"
            )

        records = []
        with open(inc_path, encoding="utf-8") as f:
            for line in f:
                if len(line.strip()) < 20:
                    continue
                # SEER fixed-width format — field positions vary by data version
                record = {
                    "patient_id": line[0:8].strip(),
                    "age_at_diagnosis": line[25:28].strip(),
                    "year_of_diagnosis": line[39:43].strip(),
                    "sex": line[23:24].strip(),
                    "race": line[19:21].strip(),
                    "state": line[96:98].strip(),
                    "county": line[98:101].strip(),
                    "stage": line[61:62].strip(),
                    "grade": line[62:63].strip(),
                    "laterality": line[56:57].strip(),
                    "histology": line[43:47].strip(),
                    "survival_months": line[232:236].strip(),
                    "vital_status": line[236:237].strip(),
                }
                records.append(record)

        logger.info("Extracted %d SEER records", len(records))
        return records

    def compute_county_incidence(self, records: list[SEERRecord]) -> dict[str, dict]:
        """Compute county-level breast cancer incidence rates."""
        from collections import Counter
        county_counts: Counter[str] = Counter()
        county_stages: dict[str, Counter[str]] = {}

        for rec in records:
            key = f"{rec.state}_{rec.county}"
            county_counts[key] += 1
            if key not in county_stages:
                county_stages[key] = Counter()
            county_stages[key][rec.stage] += 1

        return {
            county: {
                "total_cases": count,
                "stage_distribution": dict(county_stages.get(county, {})),
            }
            for county, count in county_counts.items()
        }

    def transform(self, raw: list[dict]) -> list[SEERRecord]:
        records = []
        for row in raw:
            try:
                year = int(row.get("year_of_diagnosis", 0))
                if year < self.config.year_start or year > self.config.year_end:
                    continue

                records.append(SEERRecord(
                    patient_id=row.get("patient_id", ""),
                    age_at_diagnosis=int(row.get("age_at_diagnosis", 0)),
                    year_of_diagnosis=year,
                    sex=row.get("sex", ""),
                    race=row.get("race", ""),
                    origin=row.get("origin", ""),
                    state=row.get("state", ""),
                    county=row.get("county", ""),
                    stage=self.STAGE_MAP.get(row.get("stage", ""), "unknown"),
                    grade=row.get("grade", ""),
                    laterality=row.get("laterality", ""),
                    histology=row.get("histology", ""),
                    er_status=row.get("er_status", ""),
                    pr_status=row.get("pr_status", ""),
                    her2_status=row.get("her2_status", ""),
                    survival_months=int(row.get("survival_months", 0)),
                    vital_status=row.get("vital_status", ""),
                ))
            except (ValueError, KeyError):
                pass

        logger.info("Transformed %d SEER records", len(records))
        return records

    def load(self, records: list[SEERRecord]) -> Path:
        output = self.config.processed_dir / "seer_processed.jsonl"
        with open(output, "w", encoding="utf-8") as f:
            for rec in records:
                f.write(json.dumps(rec.__dict__) + "\n")
        return output

    def run(self) -> Path:
        raw = self.extract()
        records = self.transform(raw)
        return self.load(records)
