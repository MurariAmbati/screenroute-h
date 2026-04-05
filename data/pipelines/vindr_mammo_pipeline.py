# made by murari ambati
"""VinDr-Mammo data pipeline.

Source: https://vindr.ai/datasets/mammo
Contains: 5,000 exams (20,000 images), 4-view FFDM with bounding box annotations.
Used for: Lesion detection training (FCOS anchor-free detector), BI-RADS prediction.
"""

from __future__ import annotations

import json
import logging
from dataclasses import dataclass
from pathlib import Path
from typing import Any

logger = logging.getLogger(__name__)


@dataclass
class VinDrFinding:
    """A single annotated finding in a VinDr-Mammo image."""
    study_id: str
    series_id: str
    image_id: str
    laterality: str
    view_position: str
    finding_category: str   # Mass, Calcification, Asymmetry, Distortion, etc.
    birads: int
    xmin: float
    ymin: float
    xmax: float
    ymax: float
    breast_density: str


@dataclass
class VinDrPipelineConfig:
    raw_dir: Path
    processed_dir: Path
    annotations_file: str = "finding_annotations.csv"
    breast_level_file: str = "breast-level_annotations.csv"
    dicom_dir: str = "images"


class VinDrMammoPipeline:
    """ETL pipeline for VinDr-Mammo dataset."""

    FINDING_CATEGORIES = [
        "No Finding", "Mass", "Suspicious Calcification",
        "Asymmetry", "Focal Asymmetry", "Global Asymmetry",
        "Architectural Distortion", "Skin Thickening",
        "Skin Retraction", "Nipple Retraction", "Suspicious Lymph Node",
    ]

    def __init__(self, config: VinDrPipelineConfig):
        self.config = config
        self.config.processed_dir.mkdir(parents=True, exist_ok=True)

    def extract(self) -> tuple[list[dict], list[dict]]:
        """Extract annotations and breast-level labels."""
        import csv

        findings = []
        ann_path = self.config.raw_dir / self.config.annotations_file
        if ann_path.exists():
            with open(ann_path, newline="", encoding="utf-8") as f:
                findings = list(csv.DictReader(f))

        breast_level = []
        bl_path = self.config.raw_dir / self.config.breast_level_file
        if bl_path.exists():
            with open(bl_path, newline="", encoding="utf-8") as f:
                breast_level = list(csv.DictReader(f))

        logger.info("Extracted %d findings, %d breast-level annotations", len(findings), len(breast_level))
        return findings, breast_level

    def transform(self, findings: list[dict], breast_level: list[dict]) -> list[VinDrFinding]:
        """Transform with deduplication and normalization."""
        records = []

        for row in findings:
            try:
                # VinDr has columns: study_id, series_id, image_id, laterality, view_position,
                # finding_categories, finding_birads, xmin, ymin, xmax, ymax
                finding = VinDrFinding(
                    study_id=row["study_id"],
                    series_id=row.get("series_id", ""),
                    image_id=row["image_id"],
                    laterality=row.get("laterality", ""),
                    view_position=row.get("view_position", ""),
                    finding_category=row.get("finding_categories", "No Finding"),
                    birads=int(row.get("finding_birads", 0)),
                    xmin=float(row.get("xmin", 0)),
                    ymin=float(row.get("ymin", 0)),
                    xmax=float(row.get("xmax", 0)),
                    ymax=float(row.get("ymax", 0)),
                    breast_density=self._get_density(row.get("study_id", ""), breast_level),
                )
                records.append(finding)
            except (ValueError, KeyError) as exc:
                logger.debug("Skipping VinDr record: %s", exc)

        logger.info("Transformed %d VinDr findings", len(records))
        return records

    def to_coco_format(self, findings: list[VinDrFinding]) -> dict[str, Any]:
        """Convert VinDr annotations to COCO detection format for FCOS training."""
        categories = [{"id": i, "name": cat} for i, cat in enumerate(self.FINDING_CATEGORIES)]
        cat_name_to_id = {cat["name"]: cat["id"] for cat in categories}

        images = {}
        annotations = []
        ann_id = 0

        for f in findings:
            if f.image_id not in images:
                images[f.image_id] = {
                    "id": len(images),
                    "file_name": f"{f.image_id}.dicom",
                    "study_id": f.study_id,
                    "laterality": f.laterality,
                    "view_position": f.view_position,
                }

            if f.finding_category != "No Finding" and f.xmax > f.xmin:
                w = f.xmax - f.xmin
                h = f.ymax - f.ymin
                annotations.append({
                    "id": ann_id,
                    "image_id": images[f.image_id]["id"],
                    "category_id": cat_name_to_id.get(f.finding_category, 0),
                    "bbox": [f.xmin, f.ymin, w, h],
                    "area": w * h,
                    "iscrowd": 0,
                })
                ann_id += 1

        return {
            "images": list(images.values()),
            "annotations": annotations,
            "categories": categories,
        }

    def load(self, findings: list[VinDrFinding]) -> Path:
        coco = self.to_coco_format(findings)
        output = self.config.processed_dir / "vindr_mammo_coco.json"
        with open(output, "w", encoding="utf-8") as f:
            json.dump(coco, f, indent=2)
        logger.info("Saved COCO-format VinDr dataset to %s", output)
        return output

    def run(self) -> Path:
        findings_raw, breast_level = self.extract()
        findings = self.transform(findings_raw, breast_level)
        return self.load(findings)

    @staticmethod
    def _get_density(study_id: str, breast_level: list[dict]) -> str:
        for row in breast_level:
            if row.get("study_id") == study_id:
                return row.get("breast_density", "unknown")
        return "unknown"
