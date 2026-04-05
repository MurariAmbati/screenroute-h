# made by murari ambati
"""
Clinical guideline versioning and comparison engine.

Manages versioned clinical practice guideline snapshots, detects changes
between versions, and provides structured diffs for audit trails.
"""

from __future__ import annotations

import uuid
from dataclasses import dataclass, field
from datetime import datetime, timezone
from enum import Enum
from typing import Any


class GuidelineOrganization(str, Enum):
    USPSTF = "uspstf"
    ACR = "acr"
    ACS = "acs"
    NCCN = "nccn"
    ESMO = "esmo"
    NICE = "nice"
    CTFPHC = "ctfphc"
    SCREENROUTE = "screenroute"


class ChangeType(str, Enum):
    AGE_START = "age_start_changed"
    AGE_STOP = "age_stop_changed"
    INTERVAL = "interval_changed"
    MODALITY = "modality_changed"
    RISK_THRESHOLD = "risk_threshold_changed"
    POPULATION_SCOPE = "population_scope_changed"
    SUPPLEMENTAL_ADDED = "supplemental_screening_added"
    SUPPLEMENTAL_REMOVED = "supplemental_screening_removed"
    EVIDENCE_LEVEL = "evidence_level_changed"
    RECOMMENDATION_GRADE = "recommendation_grade_changed"
    NEW_RECOMMENDATION = "new_recommendation"
    WITHDRAWN = "recommendation_withdrawn"


@dataclass
class GuidelineRecommendation:
    recommendation_id: str
    population: str
    risk_category: str
    modality: str
    start_age: int
    stop_age: int
    interval_months: int
    supplemental: list[str] = field(default_factory=list)
    evidence_level: str = ""
    grade: str = ""
    conditions: list[str] = field(default_factory=list)
    notes: str = ""


@dataclass
class GuidelineVersion:
    version_id: str = field(default_factory=lambda: str(uuid.uuid4()))
    organization: GuidelineOrganization = GuidelineOrganization.USPSTF
    version: str = ""
    published_date: str = ""
    effective_date: str = ""
    created_at: datetime = field(default_factory=lambda: datetime.now(timezone.utc))
    recommendations: list[GuidelineRecommendation] = field(default_factory=list)
    metadata: dict[str, Any] = field(default_factory=dict)
    source_url: str = ""
    citation: str = ""

    @property
    def full_name(self) -> str:
        return f"{self.organization.value} v{self.version} ({self.published_date})"


@dataclass
class GuidelineChange:
    change_type: ChangeType
    recommendation_id: str
    field_name: str
    old_value: Any
    new_value: Any
    clinical_significance: str = ""


class GuidelineVersionManager:
    """Manage clinical guideline versions with structured diffing."""

    def __init__(self):
        self._versions: dict[str, list[GuidelineVersion]] = {}

    def register_version(self, version: GuidelineVersion) -> None:
        org = version.organization.value
        if org not in self._versions:
            self._versions[org] = []
        self._versions[org].append(version)
        self._versions[org].sort(key=lambda v: v.effective_date)

    def get_current(self, org: GuidelineOrganization) -> GuidelineVersion | None:
        versions = self._versions.get(org.value, [])
        return versions[-1] if versions else None

    def get_version_history(self, org: GuidelineOrganization) -> list[GuidelineVersion]:
        return self._versions.get(org.value, [])

    def diff_versions(
        self,
        version_a: GuidelineVersion,
        version_b: GuidelineVersion,
    ) -> list[GuidelineChange]:
        """Compute structured diff between two guideline versions."""
        changes = []

        recs_a = {r.recommendation_id: r for r in version_a.recommendations}
        recs_b = {r.recommendation_id: r for r in version_b.recommendations}

        # New recommendations
        for rid in set(recs_b) - set(recs_a):
            changes.append(GuidelineChange(
                change_type=ChangeType.NEW_RECOMMENDATION,
                recommendation_id=rid,
                field_name="recommendation",
                old_value=None,
                new_value=recs_b[rid],
            ))

        # Withdrawn recommendations
        for rid in set(recs_a) - set(recs_b):
            changes.append(GuidelineChange(
                change_type=ChangeType.WITHDRAWN,
                recommendation_id=rid,
                field_name="recommendation",
                old_value=recs_a[rid],
                new_value=None,
            ))

        # Modified recommendations
        for rid in set(recs_a) & set(recs_b):
            a, b = recs_a[rid], recs_b[rid]

            field_change_map = {
                "start_age": ChangeType.AGE_START,
                "stop_age": ChangeType.AGE_STOP,
                "interval_months": ChangeType.INTERVAL,
                "modality": ChangeType.MODALITY,
                "evidence_level": ChangeType.EVIDENCE_LEVEL,
                "grade": ChangeType.RECOMMENDATION_GRADE,
            }

            for field_name, change_type in field_change_map.items():
                old_val = getattr(a, field_name)
                new_val = getattr(b, field_name)
                if old_val != new_val:
                    changes.append(GuidelineChange(
                        change_type=change_type,
                        recommendation_id=rid,
                        field_name=field_name,
                        old_value=old_val,
                        new_value=new_val,
                    ))

            # Supplemental screening changes
            added = set(b.supplemental) - set(a.supplemental)
            for s in added:
                changes.append(GuidelineChange(
                    change_type=ChangeType.SUPPLEMENTAL_ADDED,
                    recommendation_id=rid,
                    field_name="supplemental",
                    old_value=None,
                    new_value=s,
                ))

            removed = set(a.supplemental) - set(b.supplemental)
            for s in removed:
                changes.append(GuidelineChange(
                    change_type=ChangeType.SUPPLEMENTAL_REMOVED,
                    recommendation_id=rid,
                    field_name="supplemental",
                    old_value=s,
                    new_value=None,
                ))

        return changes

    def assess_impact(self, changes: list[GuidelineChange]) -> dict:
        """Assess clinical impact of guideline changes."""
        high_impact = [c for c in changes if c.change_type in (
            ChangeType.AGE_START, ChangeType.INTERVAL,
            ChangeType.MODALITY, ChangeType.NEW_RECOMMENDATION,
            ChangeType.WITHDRAWN,
        )]
        medium_impact = [c for c in changes if c.change_type in (
            ChangeType.AGE_STOP, ChangeType.SUPPLEMENTAL_ADDED,
            ChangeType.RISK_THRESHOLD,
        )]
        low_impact = [c for c in changes if c not in high_impact and c not in medium_impact]

        return {
            "total_changes": len(changes),
            "high_impact": len(high_impact),
            "medium_impact": len(medium_impact),
            "low_impact": len(low_impact),
            "affected_populations": list({c.recommendation_id for c in changes}),
            "change_types": list({c.change_type.value for c in changes}),
        }
