# made by murari ambati
"""CDD-CESM (Categorized Digital Database for Contrast-Enhanced Spectral Mammography) pipeline.

Source: https://wiki.cancerimagingarchive.net/pages/viewpage.action?pageId=109379611
Contains: 326 patients with contrast-enhanced spectral mammography images.
Used for: Multi-modality fusion, contrast-enhanced imaging model fine-tuning.
"""

from __future__ import annotations

import csv
import json
import logging
from dataclasses import dataclass
from pathlib import Path

logger = logging.getLogger(__name__)


@dataclass
class CDDCESMCase:
    """A single CDD-CESM case."""
    patient_id: str
    age: int
    laterality: str
    view: str
    image_type: str          # low_energy, subtracted
    birads: str
    pathology: str
    abnormality_type: str
    image_path: str


@dataclass
class CDDCESMPipelineConfig:
    raw_dir: Path
    processed_dir: Path
    annotations_file: str = "Radiology_hand_drawn_segmentations_v2.csv"


class CDDCESMPipeline:
    """ETL pipeline for CDD-CESM dataset."""

    def __init__(self, config: CDDCESMPipelineConfig):
        self.config = config
        self.config.processed_dir.mkdir(parents=True, exist_ok=True)

    def extract(self) -> list[dict]:
        ann_path = self.config.raw_dir / self.config.annotations_file
        if not ann_path.exists():
            raise FileNotFoundError(f"CDD-CESM annotations not found: {ann_path}")
        with open(ann_path, newline="", encoding="utf-8") as f:
            return list(csv.DictReader(f))

    def transform(self, raw: list[dict]) -> list[CDDCESMCase]:
        records = []
        for row in raw:
            records.append(CDDCESMCase(
                patient_id=row.get("Patient_ID", ""),
                age=int(row.get("Age", 0)),
                laterality=row.get("Laterality", ""),
                view=row.get("View", ""),
                image_type=row.get("Image_Type", "low_energy"),
                birads=row.get("BI-RADS", ""),
                pathology=row.get("Pathology", ""),
                abnormality_type=row.get("Abnormality_Type", ""),
                image_path=row.get("Image_Path", ""),
            ))
        logger.info("Transformed %d CDD-CESM cases", len(records))
        return records

    def load(self, records: list[CDDCESMCase]) -> Path:
        output = self.config.processed_dir / "cdd_cesm_processed.jsonl"
        with open(output, "w", encoding="utf-8") as f:
            for rec in records:
                f.write(json.dumps(rec.__dict__) + "\n")
        return output

    def run(self) -> Path:
        raw = self.extract()
        records = self.transform(raw)
        return self.load(records)
