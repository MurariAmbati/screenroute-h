# made by murari ambati
"""INbreast data pipeline.

Source: https://medicalresearch.inescporto.pt/breastresearch/index.php/INbreast
Contains: 410 mammographic exams with pixel-level annotations and BI-RADS.
Used for: High-quality lesion segmentation, BI-RADS sub-category prediction.
"""

from __future__ import annotations

import json
import logging
import xml.etree.ElementTree as ET
from dataclasses import dataclass
from pathlib import Path

logger = logging.getLogger(__name__)


@dataclass
class INbreastCase:
    """A single INbreast case."""
    patient_id: str
    file_name: str
    laterality: str
    view: str
    acr_density: int     # ACR density 1-4
    birads: int
    findings: list[str]
    contour_annotations: list[list[tuple[float, float]]]  # Pixel-level contours


@dataclass
class INbreastPipelineConfig:
    raw_dir: Path
    processed_dir: Path
    csv_file: str = "INbreast.csv"
    xml_dir: str = "AllXML"
    dicom_dir: str = "AllDICOMs"


class INbreastPipeline:
    """ETL pipeline for INbreast dataset."""

    def __init__(self, config: INbreastPipelineConfig):
        self.config = config
        self.config.processed_dir.mkdir(parents=True, exist_ok=True)

    def extract(self) -> list[dict]:
        import csv
        csv_path = self.config.raw_dir / self.config.csv_file
        if not csv_path.exists():
            raise FileNotFoundError(f"INbreast CSV not found: {csv_path}")
        with open(csv_path, newline="", encoding="utf-8") as f:
            return list(csv.DictReader(f, delimiter=";"))

    def parse_xml_annotations(self, file_name: str) -> list[list[tuple[float, float]]]:
        """Parse pixel-level contour annotations from XML."""
        xml_dir = self.config.raw_dir / self.config.xml_dir
        xml_file = xml_dir / f"{file_name}.xml"

        if not xml_file.exists():
            return []

        contours = []
        tree = ET.parse(xml_file)  # noqa: S314 — trusted local data
        root = tree.getroot()

        for roi in root.iter("dict"):
            points = []
            point_str = ""
            for elem in roi:
                if elem.tag == "string" and elem.text and "Point_px" in elem.text:
                    point_str = elem.text
            if point_str:
                # Parse (x, y) pairs from string
                pairs = point_str.strip("()").split(")(")
                for pair in pairs:
                    parts = pair.strip().split(",")
                    if len(parts) == 2:
                        try:
                            points.append((float(parts[0]), float(parts[1])))
                        except ValueError:
                            pass
            if points:
                contours.append(points)

        return contours

    def transform(self, raw: list[dict]) -> list[INbreastCase]:
        records = []
        for row in raw:
            file_name = row.get("File Name", "").strip()
            contours = self.parse_xml_annotations(file_name)

            records.append(INbreastCase(
                patient_id=row.get("Patient ID", ""),
                file_name=file_name,
                laterality=row.get("Laterality", ""),
                view=row.get("View", ""),
                acr_density=int(row.get("ACR", 0)),
                birads=int(row.get("Bi-Rads", 0)),
                findings=[f.strip() for f in row.get("Findings", "").split("/") if f.strip()],
                contour_annotations=contours,
            ))

        logger.info("Transformed %d INbreast cases", len(records))
        return records

    def load(self, records: list[INbreastCase]) -> Path:
        output = self.config.processed_dir / "inbreast_processed.jsonl"
        with open(output, "w", encoding="utf-8") as f:
            for rec in records:
                f.write(json.dumps(rec.__dict__) + "\n")
        logger.info("Saved %d INbreast records to %s", len(records), output)
        return output

    def run(self) -> Path:
        raw = self.extract()
        transformed = self.transform(raw)
        return self.load(transformed)
