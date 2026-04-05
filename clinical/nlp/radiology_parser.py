# made by murari ambati
"""
Clinical NLP pipeline for radiology report parsing.

Processes free-text mammography and breast MRI reports to extract
structured findings: BI-RADS categories, masses, calcifications,
architectural distortions, and recommendations.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from enum import Enum
from typing import Any


class FindingType(str, Enum):
    MASS = "mass"
    CALCIFICATION = "calcification"
    ARCHITECTURAL_DISTORTION = "architectural_distortion"
    ASYMMETRY = "asymmetry"
    LYMPH_NODE = "lymph_node"
    SKIN_THICKENING = "skin_thickening"
    NIPPLE_RETRACTION = "nipple_retraction"
    ENHANCEMENT = "enhancement"  # MRI
    NON_MASS_ENHANCEMENT = "non_mass_enhancement"  # MRI


class Laterality(str, Enum):
    RIGHT = "right"
    LEFT = "left"
    BILATERAL = "bilateral"


class BiRadsCategory(str, Enum):
    BIRADS_0 = "0"
    BIRADS_1 = "1"
    BIRADS_2 = "2"
    BIRADS_3 = "3"
    BIRADS_4A = "4a"
    BIRADS_4B = "4b"
    BIRADS_4C = "4c"
    BIRADS_5 = "5"
    BIRADS_6 = "6"


class BreastDensity(str, Enum):
    A = "a"  # Almost entirely fatty
    B = "b"  # Scattered fibroglandular
    C = "c"  # Heterogeneously dense
    D = "d"  # Extremely dense


@dataclass
class RadiologyFinding:
    finding_type: FindingType
    laterality: Laterality | None = None
    location: str = ""
    clock_position: str = ""
    distance_from_nipple_cm: float | None = None
    size_mm: float | None = None
    shape: str = ""
    margin: str = ""
    density: str = ""
    morphology: str = ""
    distribution: str = ""
    confidence: float = 0.0


@dataclass
class StructuredReport:
    raw_text: str
    modality: str = "mammography"
    birads_category: BiRadsCategory | None = None
    breast_density: BreastDensity | None = None
    findings: list[RadiologyFinding] = field(default_factory=list)
    recommendation: str = ""
    comparison_date: str | None = None
    impression: str = ""
    laterality: Laterality | None = None
    is_screening: bool = True
    extracted_entities: dict[str, Any] = field(default_factory=dict)


BIRADS_PATTERNS = [
    (r"bi-?rads\s*(?:category\s*)?[:\s]*0", BiRadsCategory.BIRADS_0),
    (r"bi-?rads\s*(?:category\s*)?[:\s]*1", BiRadsCategory.BIRADS_1),
    (r"bi-?rads\s*(?:category\s*)?[:\s]*2", BiRadsCategory.BIRADS_2),
    (r"bi-?rads\s*(?:category\s*)?[:\s]*3", BiRadsCategory.BIRADS_3),
    (r"bi-?rads\s*(?:category\s*)?[:\s]*4a", BiRadsCategory.BIRADS_4A),
    (r"bi-?rads\s*(?:category\s*)?[:\s]*4b", BiRadsCategory.BIRADS_4B),
    (r"bi-?rads\s*(?:category\s*)?[:\s]*4c", BiRadsCategory.BIRADS_4C),
    (r"bi-?rads\s*(?:category\s*)?[:\s]*5", BiRadsCategory.BIRADS_5),
    (r"bi-?rads\s*(?:category\s*)?[:\s]*6", BiRadsCategory.BIRADS_6),
]

DENSITY_PATTERNS = [
    (r"(?:almost\s+)?entirely\s+fatty|density\s*[:\s]*a\b", BreastDensity.A),
    (r"scattered\s+(?:areas\s+of\s+)?fibroglandular|density\s*[:\s]*b\b", BreastDensity.B),
    (r"heterogeneously\s+dense|density\s*[:\s]*c\b", BreastDensity.C),
    (r"extremely\s+dense|density\s*[:\s]*d\b", BreastDensity.D),
]

FINDING_PATTERNS = {
    FindingType.MASS: r"\b(mass|nodule|lump)\b",
    FindingType.CALCIFICATION: r"\b(calcification|microcalcification|macrocalcification)\b",
    FindingType.ARCHITECTURAL_DISTORTION: r"\barchitectural\s+distortion\b",
    FindingType.ASYMMETRY: r"\b(asymmetry|focal\s+asymmetry|global\s+asymmetry|developing\s+asymmetry)\b",
    FindingType.LYMPH_NODE: r"\blymph\s*node\b",
    FindingType.SKIN_THICKENING: r"\bskin\s+thickening\b",
    FindingType.ENHANCEMENT: r"\b(enhancement|enhancing)\b",
}


class RadiologyNLPPipeline:
    """Extract structured data from free-text radiology reports."""

    def parse_report(self, text: str, modality: str = "mammography") -> StructuredReport:
        text_lower = text.lower()

        report = StructuredReport(
            raw_text=text,
            modality=modality,
        )

        report.birads_category = self._extract_birads(text_lower)
        report.breast_density = self._extract_density(text_lower)
        report.findings = self._extract_findings(text_lower)
        report.laterality = self._extract_laterality(text_lower)
        report.recommendation = self._extract_recommendation(text_lower)
        report.impression = self._extract_section(text, "impression")
        report.is_screening = "screening" in text_lower

        comp_match = re.search(r"comparison[:\s]+(\d{1,2}[/-]\d{1,2}[/-]\d{2,4})", text_lower)
        if comp_match:
            report.comparison_date = comp_match.group(1)

        return report

    def _extract_birads(self, text: str) -> BiRadsCategory | None:
        for pattern, category in reversed(BIRADS_PATTERNS):
            if re.search(pattern, text, re.IGNORECASE):
                return category
        return None

    def _extract_density(self, text: str) -> BreastDensity | None:
        for pattern, density in DENSITY_PATTERNS:
            if re.search(pattern, text, re.IGNORECASE):
                return density
        return None

    def _extract_findings(self, text: str) -> list[RadiologyFinding]:
        findings = []
        for finding_type, pattern in FINDING_PATTERNS.items():
            for match in re.finditer(pattern, text, re.IGNORECASE):
                start = max(0, match.start() - 100)
                end = min(len(text), match.end() + 100)
                context = text[start:end]

                finding = RadiologyFinding(
                    finding_type=finding_type,
                    laterality=self._extract_laterality(context),
                )

                size_match = re.search(r"(\d+(?:\.\d+)?)\s*(?:mm|cm)", context)
                if size_match:
                    size = float(size_match.group(1))
                    if "cm" in context[size_match.start():size_match.end() + 3]:
                        size *= 10
                    finding.size_mm = size

                clock_match = re.search(r"(\d{1,2})\s*(?:o['\u2019]?clock|oclock)", context)
                if clock_match:
                    finding.clock_position = f"{clock_match.group(1)} o'clock"

                for shape in ["round", "oval", "irregular", "lobulated"]:
                    if shape in context:
                        finding.shape = shape
                        break

                for margin in ["circumscribed", "obscured", "microlobulated", "indistinct", "spiculated"]:
                    if margin in context:
                        finding.margin = margin
                        break

                findings.append(finding)

        return findings

    def _extract_laterality(self, text: str) -> Laterality | None:
        if "bilateral" in text:
            return Laterality.BILATERAL
        has_right = bool(re.search(r"\bright\b", text))
        has_left = bool(re.search(r"\bleft\b", text))
        if has_right and has_left:
            return Laterality.BILATERAL
        if has_right:
            return Laterality.RIGHT
        if has_left:
            return Laterality.LEFT
        return None

    def _extract_recommendation(self, text: str) -> str:
        rec_patterns = [
            r"recommend(?:ation)?s?[:\s]+(.*?)(?:\.|$)",
            r"suggest(?:ion)?s?[:\s]+(.*?)(?:\.|$)",
            r"follow[- ]?up[:\s]+(.*?)(?:\.|$)",
        ]
        for pattern in rec_patterns:
            match = re.search(pattern, text, re.IGNORECASE)
            if match:
                return match.group(1).strip()
        return ""

    def _extract_section(self, text: str, section_name: str) -> str:
        pattern = rf"{section_name}\s*[:\n]\s*(.*?)(?:\n\s*\n|\n[A-Z]|$)"
        match = re.search(pattern, text, re.IGNORECASE | re.DOTALL)
        return match.group(1).strip() if match else ""
