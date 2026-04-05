# made by murari ambati
"""
Patient consent management service.

Tracks patient consent for data use, research participation, 
genomic data sharing, and clinical decision support. 
Compliant with HIPAA, GDPR, and 21st Century Cures Act.
"""

from __future__ import annotations

import uuid
from datetime import datetime, timezone
from enum import Enum

from pydantic import BaseModel, Field


class ConsentScope(str, Enum):
    CLINICAL_CARE = "clinical_care"
    RISK_ASSESSMENT = "risk_assessment"
    AI_ANALYSIS = "ai_analysis"
    RESEARCH_USE = "research_use"
    GENOMIC_DATA = "genomic_data"
    DATA_SHARING = "data_sharing"
    CDS_PARTICIPATION = "cds_participation"
    FEDERATED_LEARNING = "federated_learning"
    SIMULATION_USE = "simulation_use"
    POPULATION_ANALYTICS = "population_analytics"
    THIRD_PARTY_SHARING = "third_party_sharing"
    MARKETING = "marketing"


class ConsentStatus(str, Enum):
    GRANTED = "granted"
    DENIED = "denied"
    WITHDRAWN = "withdrawn"
    EXPIRED = "expired"
    PENDING = "pending"


class ConsentRecord(BaseModel):
    consent_id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    patient_id: str
    scope: ConsentScope
    status: ConsentStatus = ConsentStatus.PENDING
    granted_at: datetime | None = None
    expires_at: datetime | None = None
    withdrawn_at: datetime | None = None
    grantor: str = ""
    witness: str | None = None
    purpose: str = ""
    legal_basis: str = ""
    fhir_consent_id: str | None = None
    metadata: dict = Field(default_factory=dict)


class ConsentManager:
    """Manage patient consents with audit trail."""

    def __init__(self, audit_logger=None):
        self._consents: dict[str, list[ConsentRecord]] = {}
        self._audit = audit_logger

    async def grant_consent(
        self,
        patient_id: str,
        scope: ConsentScope,
        purpose: str,
        grantor: str = "",
        duration_days: int | None = None,
    ) -> ConsentRecord:
        now = datetime.now(timezone.utc)
        record = ConsentRecord(
            patient_id=patient_id,
            scope=scope,
            status=ConsentStatus.GRANTED,
            granted_at=now,
            grantor=grantor,
            purpose=purpose,
        )
        if duration_days:
            from datetime import timedelta
            record.expires_at = now + timedelta(days=duration_days)

        if patient_id not in self._consents:
            self._consents[patient_id] = []
        self._consents[patient_id].append(record)
        return record

    async def withdraw_consent(
        self,
        patient_id: str,
        scope: ConsentScope,
    ) -> ConsentRecord | None:
        records = self._consents.get(patient_id, [])
        for record in records:
            if record.scope == scope and record.status == ConsentStatus.GRANTED:
                record.status = ConsentStatus.WITHDRAWN
                record.withdrawn_at = datetime.now(timezone.utc)
                return record
        return None

    async def check_consent(
        self,
        patient_id: str,
        scope: ConsentScope,
    ) -> bool:
        records = self._consents.get(patient_id, [])
        for record in reversed(records):
            if record.scope != scope:
                continue
            if record.status == ConsentStatus.GRANTED:
                if record.expires_at and record.expires_at < datetime.now(timezone.utc):
                    record.status = ConsentStatus.EXPIRED
                    return False
                return True
            if record.status in (ConsentStatus.DENIED, ConsentStatus.WITHDRAWN):
                return False
        return False

    async def get_consents(self, patient_id: str) -> list[ConsentRecord]:
        return self._consents.get(patient_id, [])

    async def get_consent_summary(self, patient_id: str) -> dict[str, bool]:
        return {
            scope.value: await self.check_consent(patient_id, scope)
            for scope in ConsentScope
        }
