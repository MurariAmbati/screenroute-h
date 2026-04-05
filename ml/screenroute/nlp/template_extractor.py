# made by murari ambati
"""Report template extractor for structured data mining.

Identifies report sections and extracts template-conforming structured data
from semi-structured radiology reports.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field


@dataclass
class ReportSection:
    """A section extracted from a radiology report."""
    heading: str
    content: str
    start_pos: int
    end_pos: int


@dataclass
class StructuredTemplate:
    """Structured data extracted from report template patterns."""
    exam_type: str = ""
    indication: str = ""
    comparison: str = ""
    technique: str = ""
    findings: str = ""
    impression: str = ""
    recommendation: str = ""
    additional_sections: dict[str, str] = field(default_factory=dict)


class TemplateExtractor:
    """Extract structured data from semi-structured radiology reports.

    Handles common report formats:
    - ACR NBSS-compliant templates
    - Epic-generated mammography reports
    - Free-text dictation with standard headings
    """

    SECTION_PATTERNS = [
        r"(?:EXAM(?:INATION)?|PROCEDURE)\s*[:.]?\s*(.*?)(?=\n[A-Z]|\Z)",
        r"(?:INDICATION|CLINICAL\s+(?:HISTORY|INFORMATION))\s*[:.]?\s*(.*?)(?=\n[A-Z]|\Z)",
        r"(?:COMPARISON|PRIOR)\s*[:.]?\s*(.*?)(?=\n[A-Z]|\Z)",
        r"(?:TECHNIQUE|PROTOCOL)\s*[:.]?\s*(.*?)(?=\n[A-Z]|\Z)",
        r"(?:FINDINGS?)\s*[:.]?\s*(.*?)(?=\n[A-Z]|\Z)",
        r"(?:IMPRESSION|ASSESSMENT)\s*[:.]?\s*(.*?)(?=\n[A-Z]|\Z)",
        r"(?:RECOMMENDATION)\s*[:.]?\s*(.*?)(?=\n[A-Z]|\Z)",
    ]

    SECTION_NAMES = [
        "exam_type", "indication", "comparison", "technique",
        "findings", "impression", "recommendation",
    ]

    def extract(self, report_text: str) -> StructuredTemplate:
        """Extract structured template from report text."""
        template = StructuredTemplate()

        for pattern, section_name in zip(self.SECTION_PATTERNS, self.SECTION_NAMES):
            match = re.search(pattern, report_text, re.IGNORECASE | re.DOTALL)
            if match:
                setattr(template, section_name, match.group(1).strip())

        return template

    def identify_sections(self, report_text: str) -> list[ReportSection]:
        """Identify all sections in a report."""
        heading_pattern = re.compile(r"^([A-Z][A-Z\s/]+)\s*[:.]", re.MULTILINE)
        sections = []
        matches = list(heading_pattern.finditer(report_text))

        for i, match in enumerate(matches):
            start = match.end()
            end = matches[i + 1].start() if i + 1 < len(matches) else len(report_text)
            sections.append(ReportSection(
                heading=match.group(1).strip(),
                content=report_text[start:end].strip(),
                start_pos=match.start(),
                end_pos=end,
            ))

        return sections
