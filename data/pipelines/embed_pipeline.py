# made by murari ambati
"""EMBED (EMory BrEast imaging Dataset) data pipeline.

Source: https://github.com/Emory-HITI/EMBED_Open_Data
Contains: 116K mammography studies (3.5M images) with demographics, BI-RADS, density, pathology.
Used for: Imaging model training, density estimation, multi-view fusion.
"""

from __future__ import annotations

import json
import logging
from dataclasses import dataclass
from pathlib import Path
from typing import Any

logger = logging.getLogger(__name__)


@dataclass
class EMBEDStudy:
    """A single EMBED mammography study."""
    empi_anon: str
    acc_anon: str
    study_date_anon: str
    age_at_study: int
    race: str
    ethnicity: str
    laterality: str
    view_position: str      # CC, MLO
    image_type: str          # 2D, 3D/tomo
    birads: str
    breast_density: str      # a, b, c, d
    path_severity: str
    tissue_type: str
    image_path: str


@dataclass
class EMBEDPipelineConfig:
    """Configuration for the EMBED ETL pipeline."""
    raw_dir: Path
    processed_dir: Path
    dicom_dir: Path | None = None
    metadata_file: str = "EMBED_OpenData_metadata.csv"
    include_tomosynthesis: bool = True


class EMBEDPipeline:
    """ETL pipeline for Emory Breast Imaging Dataset."""

    DENSITY_MAP = {"a": 1, "b": 2, "c": 3, "d": 4}
    BIRADS_MAP = {"0": 0, "1": 1, "2": 2, "3": 3, "4": 4, "5": 5, "6": 6}

    def __init__(self, config: EMBEDPipelineConfig):
        self.config = config
        self.config.processed_dir.mkdir(parents=True, exist_ok=True)

    def extract(self) -> list[dict[str, Any]]:
        """Extract EMBED metadata from CSV."""
        import csv

        meta_path = self.config.raw_dir / self.config.metadata_file
        if not meta_path.exists():
            raise FileNotFoundError(
                f"EMBED metadata not found: {meta_path}. "
                "Download from https://github.com/Emory-HITI/EMBED_Open_Data"
            )

        records = []
        with open(meta_path, newline="", encoding="utf-8") as f:
            reader = csv.DictReader(f)
            for row in reader:
                records.append(row)

        logger.info("Extracted %d EMBED metadata records", len(records))
        return records

    def transform(self, raw: list[dict[str, Any]]) -> list[EMBEDStudy]:
        """Transform raw EMBED records, filter by criteria."""
        studies = []

        for row in raw:
            # Skip tomosynthesis if not included
            img_type = row.get("ImageType", "2D")
            if not self.config.include_tomosynthesis and "tomo" in img_type.lower():
                continue

            try:
                study = EMBEDStudy(
                    empi_anon=row.get("empi_anon", ""),
                    acc_anon=row.get("acc_anon", ""),
                    study_date_anon=row.get("study_date_anon", ""),
                    age_at_study=int(row.get("age_at_study", 0)),
                    race=row.get("RACE_DESC", "unknown"),
                    ethnicity=row.get("ETHNIC_GROUP_DESC", "unknown"),
                    laterality=row.get("ImageLateralityFinal", ""),
                    view_position=row.get("ViewPosition", ""),
                    image_type=img_type,
                    birads=row.get("asses", ""),
                    breast_density=row.get("tissueden", ""),
                    path_severity=row.get("path_severity", ""),
                    tissue_type=row.get("side_tissue", ""),
                    image_path=row.get("anon_dicom_path", ""),
                )
                studies.append(study)
            except (ValueError, KeyError) as exc:
                logger.debug("Skipping EMBED record: %s", exc)

        logger.info("Transformed %d EMBED studies", len(studies))
        return studies

    def build_four_view_groups(self, studies: list[EMBEDStudy]) -> list[dict[str, list[EMBEDStudy]]]:
        """Group studies into 4-view mammography exams (L-CC, R-CC, L-MLO, R-MLO)."""
        from collections import defaultdict

        exam_groups: dict[str, dict[str, list[EMBEDStudy]]] = defaultdict(lambda: defaultdict(list))

        for study in studies:
            key = f"{study.empi_anon}_{study.acc_anon}"
            view_key = f"{study.laterality}_{study.view_position}"
            exam_groups[key][view_key].append(study)

        complete_exams = []
        for group in exam_groups.values():
            expected_views = {"L_CC", "R_CC", "L_MLO", "R_MLO"}
            if expected_views.issubset(set(group.keys())):
                complete_exams.append(dict(group))

        logger.info("Found %d complete 4-view exam groups", len(complete_exams))
        return complete_exams

    def load(self, studies: list[EMBEDStudy]) -> Path:
        """Save processed studies as JSON lines."""
        output_path = self.config.processed_dir / "embed_processed.jsonl"
        with open(output_path, "w", encoding="utf-8") as f:
            for study in studies:
                f.write(json.dumps(study.__dict__) + "\n")

        logger.info("Saved %d EMBED studies to %s", len(studies), output_path)
        return output_path

    def run(self) -> Path:
        raw = self.extract()
        transformed = self.transform(raw)
        return self.load(transformed)
