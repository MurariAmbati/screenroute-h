# made by murari ambati
"""Radiology report parser using NLP.

Extracts structured information from free-text radiology reports including
BI-RADS assessments, findings, and recommendations.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field


@dataclass
class ParsedFinding:
    """A single finding extracted from a radiology report."""
    finding_type: str          # mass, calcification, asymmetry, etc.
    location: str              # quadrant/clock position
    size_mm: float | None = None
    morphology: str = ""
    margin: str = ""
    density: str = ""
    associated_features: list[str] = field(default_factory=list)


@dataclass
class ParsedReport:
    """Structured radiology report."""
    birads_assessment: int | None = None
    breast_density: str | None = None
    findings: list[ParsedFinding] = field(default_factory=list)
    recommendation: str = ""
    comparison: str = ""
    clinical_history: str = ""
    laterality: str = ""
    raw_text: str = ""


class ReportParser:
    """Rule-based + regex parser for mammography reports.

    Extracts:
    - BI-RADS assessment category
    - Breast density classification
    - Individual findings with location and characteristics
    - Recommendations
    """

    BIRADS_PATTERNS = [
        (re.compile(r"BI-?RADS\s*(?:category\s*)?(\d)", re.IGNORECASE), lambda m: int(m.group(1))),
        (re.compile(r"assessment[:\s]+(\d)", re.IGNORECASE), lambda m: int(m.group(1))),
        (re.compile(r"category\s*(\d)", re.IGNORECASE), lambda m: int(m.group(1))),
    ]

    DENSITY_PATTERNS = [
        (re.compile(r"(?:density|composition)[:\s]*([A-D])\b", re.IGNORECASE), lambda m: m.group(1).upper()),
        (re.compile(r"(almost entirely fatty|scattered|heterogeneously dense|extremely dense)", re.IGNORECASE),
         lambda m: {"almost entirely fatty": "A", "scattered": "B",
                     "heterogeneously dense": "C", "extremely dense": "D"}[m.group(1).lower()]),
    ]

    FINDING_TYPES = [
        "mass", "calcification", "calcifications", "architectural distortion",
        "asymmetry", "focal asymmetry", "developing asymmetry",
        "skin thickening", "axillary lymphadenopathy",
    ]

    def parse(self, report_text: str) -> ParsedReport:
        """Parse a free-text radiology report into structured data."""
        result = ParsedReport(raw_text=report_text)

        # Extract BI-RADS
        for pattern, extractor in self.BIRADS_PATTERNS:
            match = pattern.search(report_text)
            if match:
                result.birads_assessment = extractor(match)
                break

        # Extract density
        for pattern, extractor in self.DENSITY_PATTERNS:
            match = pattern.search(report_text)
            if match:
                result.breast_density = extractor(match)
                break

        # Extract findings
        for finding_type in self.FINDING_TYPES:
            pattern = re.compile(
                rf"({finding_type})\b[^.]*",
                re.IGNORECASE,
            )
            for match in pattern.finditer(report_text):
                finding = ParsedFinding(
                    finding_type=finding_type,
                    location=self._extract_location(match.group()),
                    size_mm=self._extract_size(match.group()),
                )
                result.findings.append(finding)

        # Extract recommendation
        rec_match = re.search(
            r"recommendation[s]?[:\s]+(.*?)(?:\.|$)",
            report_text,
            re.IGNORECASE,
        )
        if rec_match:
            result.recommendation = rec_match.group(1).strip()

        return result

    @staticmethod
    def _extract_location(text: str) -> str:
        """Extract anatomical location from finding text."""
        locations = [
            "upper outer", "upper inner", "lower outer", "lower inner",
            "central", "subareolar", "axillary tail",
        ]
        for loc in locations:
            if loc in text.lower():
                return loc

        clock_match = re.search(r"(\d{1,2})\s*o'?clock", text, re.IGNORECASE)
        if clock_match:
            return f"{clock_match.group(1)} o'clock"

        return "unspecified"

    @staticmethod
    def _extract_size(text: str) -> float | None:
        """Extract finding size in mm."""
        patterns = [
            re.compile(r"(\d+\.?\d*)\s*mm"),
            re.compile(r"(\d+\.?\d*)\s*cm"),
        ]
        for pattern in patterns:
            match = pattern.search(text)
            if match:
                value = float(match.group(1))
                if "cm" in pattern.pattern:
                    value *= 10
                return value
        return None
