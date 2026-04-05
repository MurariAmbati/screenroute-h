# made by murari ambati
"""CBIS-DDSM (Curated Breast Imaging Subset of DDSM) data pipeline.

Source: https://wiki.cancerimagingarchive.net/display/Public/CBIS-DDSM
Contains: 2,620 scanned film mammograms with mass/calcification ROIs and pathology.
Used for: Lesion classification, mass margins/shape analysis, calcification morphology.
"""

from __future__ import annotations

import csv
import json
import logging
from dataclasses import dataclass
from pathlib import Path
from typing import Any

logger = logging.getLogger(__name__)


@dataclass
class CBISDDSMCase:
    """A single CBIS-DDSM case."""
    patient_id: str
    breast_density: int         # 1-4
    laterality: str             # LEFT, RIGHT
    view: str                   # CC, MLO
    abnormality_type: str       # mass, calcification
    mass_shape: str
    mass_margins: str
    calc_type: str
    calc_distribution: str
    assessment: int             # BI-RADS 0-5
    pathology: str              # BENIGN, MALIGNANT, BENIGN_WITHOUT_CALLBACK
    subtlety: int               # 1-5
    image_path: str
    roi_mask_path: str
    cropped_image_path: str


@dataclass
class CBISDDSMPipelineConfig:
    raw_dir: Path
    processed_dir: Path
    mass_train_csv: str = "mass_case_description_train_set.csv"
    mass_test_csv: str = "mass_case_description_test_set.csv"
    calc_train_csv: str = "calc_case_description_train_set.csv"
    calc_test_csv: str = "calc_case_description_test_set.csv"


class CBISDDSMPipeline:
    """ETL pipeline for CBIS-DDSM dataset."""

    def __init__(self, config: CBISDDSMPipelineConfig):
        self.config = config
        self.config.processed_dir.mkdir(parents=True, exist_ok=True)

    def extract(self) -> tuple[list[dict], list[dict]]:
        """Extract mass and calcification case descriptions."""
        mass_cases = self._read_csv(self.config.mass_train_csv) + self._read_csv(self.config.mass_test_csv)
        calc_cases = self._read_csv(self.config.calc_train_csv) + self._read_csv(self.config.calc_test_csv)
        logger.info("Extracted %d mass cases, %d calcification cases", len(mass_cases), len(calc_cases))
        return mass_cases, calc_cases

    def transform(self, mass_cases: list[dict], calc_cases: list[dict]) -> list[CBISDDSMCase]:
        """Transform mass and calcification cases into unified format."""
        records = []

        for row in mass_cases:
            records.append(CBISDDSMCase(
                patient_id=row.get("patient_id", ""),
                breast_density=int(row.get("breast_density", 0)),
                laterality=row.get("left or right breast", ""),
                view=row.get("image view", ""),
                abnormality_type="mass",
                mass_shape=row.get("mass shape", ""),
                mass_margins=row.get("mass margins", ""),
                calc_type="",
                calc_distribution="",
                assessment=int(row.get("assessment", 0)),
                pathology=row.get("pathology", ""),
                subtlety=int(row.get("subtlety", 0)),
                image_path=row.get("image file path", ""),
                roi_mask_path=row.get("ROI mask file path", ""),
                cropped_image_path=row.get("cropped image file path", ""),
            ))

        for row in calc_cases:
            records.append(CBISDDSMCase(
                patient_id=row.get("patient_id", ""),
                breast_density=int(row.get("breast density", 0)),
                laterality=row.get("left or right breast", ""),
                view=row.get("image view", ""),
                abnormality_type="calcification",
                mass_shape="",
                mass_margins="",
                calc_type=row.get("calc type", ""),
                calc_distribution=row.get("calc distribution", ""),
                assessment=int(row.get("assessment", 0)),
                pathology=row.get("pathology", ""),
                subtlety=int(row.get("subtlety", 0)),
                image_path=row.get("image file path", ""),
                roi_mask_path=row.get("ROI mask file path", ""),
                cropped_image_path=row.get("cropped image file path", ""),
            ))

        logger.info("Transformed %d CBIS-DDSM cases", len(records))
        return records

    def load(self, records: list[CBISDDSMCase]) -> Path:
        output = self.config.processed_dir / "cbis_ddsm_processed.jsonl"
        with open(output, "w", encoding="utf-8") as f:
            for rec in records:
                f.write(json.dumps(rec.__dict__) + "\n")
        logger.info("Saved %d CBIS-DDSM records to %s", len(records), output)
        return output

    def run(self) -> Path:
        mass, calc = self.extract()
        records = self.transform(mass, calc)
        return self.load(records)

    def _read_csv(self, filename: str) -> list[dict]:
        path = self.config.raw_dir / filename
        if not path.exists():
            logger.warning("Missing CBIS-DDSM file: %s", path)
            return []
        with open(path, newline="", encoding="utf-8") as f:
            return list(csv.DictReader(f))
