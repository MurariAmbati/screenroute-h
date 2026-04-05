# made by murari ambati
"""Blockchain-Inspired Immutable Audit Trail.

Tamper-evident audit chain for clinical actions using hash-linked records,
ensuring regulatory compliance and data integrity without requiring
a full distributed blockchain.
"""

from __future__ import annotations

import hashlib
import hmac
import json
import time
from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum
from typing import Any


class AuditAction(str, Enum):
    PATIENT_ACCESS = "PATIENT_ACCESS"
    RISK_COMPUTED = "RISK_COMPUTED"
    SCREENING_ORDERED = "SCREENING_ORDERED"
    RESULT_VIEWED = "RESULT_VIEWED"
    POLICY_CHANGED = "POLICY_CHANGED"
    CONSENT_GRANTED = "CONSENT_GRANTED"
    CONSENT_REVOKED = "CONSENT_REVOKED"
    DATA_EXPORTED = "DATA_EXPORTED"
    MODEL_PREDICTION = "MODEL_PREDICTION"
    GUIDELINE_OVERRIDE = "GUIDELINE_OVERRIDE"
    PHI_ACCESSED = "PHI_ACCESSED"
    REPORT_GENERATED = "REPORT_GENERATED"
    CLINICAL_DECISION = "CLINICAL_DECISION"
    WORKFLOW_TRANSITION = "WORKFLOW_TRANSITION"
    EMERGENCY_ACCESS = "EMERGENCY_ACCESS"


@dataclass
class AuditRecord:
    """A single audit entry in the chain."""
    index: int
    timestamp: float
    action: AuditAction
    actor_id: str
    actor_role: str
    patient_id: str | None
    resource_type: str
    resource_id: str
    details: dict[str, Any]
    ip_address: str = ""
    session_id: str = ""
    previous_hash: str = ""
    record_hash: str = ""
    signature: str = ""

    def compute_hash(self) -> str:
        """Compute SHA-256 hash of the record contents."""
        content = json.dumps({
            "index": self.index,
            "timestamp": self.timestamp,
            "action": self.action.value,
            "actor_id": self.actor_id,
            "actor_role": self.actor_role,
            "patient_id": self.patient_id,
            "resource_type": self.resource_type,
            "resource_id": self.resource_id,
            "details": self.details,
            "previous_hash": self.previous_hash,
        }, sort_keys=True)
        return hashlib.sha256(content.encode()).hexdigest()


class AuditChain:
    """Hash-linked chain of audit records for tamper detection."""

    def __init__(self, signing_key: bytes | None = None):
        self.chain: list[AuditRecord] = []
        self._signing_key = signing_key or b"default-key-change-in-production"
        self._create_genesis()

    def _create_genesis(self) -> None:
        """Create the genesis (first) record."""
        genesis = AuditRecord(
            index=0,
            timestamp=time.time(),
            action=AuditAction.PATIENT_ACCESS,
            actor_id="system",
            actor_role="system",
            patient_id=None,
            resource_type="audit_chain",
            resource_id="genesis",
            details={"event": "chain_initialized"},
            previous_hash="0" * 64,
        )
        genesis.record_hash = genesis.compute_hash()
        genesis.signature = self._sign(genesis.record_hash)
        self.chain.append(genesis)

    def _sign(self, data: str) -> str:
        """Sign data with HMAC-SHA256."""
        return hmac.new(
            self._signing_key, data.encode(), hashlib.sha256
        ).hexdigest()

    def append(
        self,
        action: AuditAction,
        actor_id: str,
        actor_role: str,
        resource_type: str,
        resource_id: str,
        details: dict[str, Any] | None = None,
        patient_id: str | None = None,
        ip_address: str = "",
        session_id: str = "",
    ) -> AuditRecord:
        """Append a new audit record to the chain."""
        previous = self.chain[-1]

        record = AuditRecord(
            index=len(self.chain),
            timestamp=time.time(),
            action=action,
            actor_id=actor_id,
            actor_role=actor_role,
            patient_id=patient_id,
            resource_type=resource_type,
            resource_id=resource_id,
            details=details or {},
            ip_address=ip_address,
            session_id=session_id,
            previous_hash=previous.record_hash,
        )
        record.record_hash = record.compute_hash()
        record.signature = self._sign(record.record_hash)
        self.chain.append(record)
        return record

    def verify_integrity(self) -> dict[str, Any]:
        """Verify the entire chain's integrity."""
        issues: list[dict[str, Any]] = []

        for i in range(1, len(self.chain)):
            record = self.chain[i]
            prev = self.chain[i - 1]

            # Check hash linkage
            if record.previous_hash != prev.record_hash:
                issues.append({
                    "index": i,
                    "issue": "broken_hash_link",
                    "expected": prev.record_hash,
                    "found": record.previous_hash,
                })

            # Verify record hash
            computed = record.compute_hash()
            if computed != record.record_hash:
                issues.append({
                    "index": i,
                    "issue": "hash_mismatch",
                    "expected": computed,
                    "found": record.record_hash,
                })

            # Verify signature
            expected_sig = self._sign(record.record_hash)
            if record.signature != expected_sig:
                issues.append({
                    "index": i,
                    "issue": "invalid_signature",
                })

        return {
            "valid": len(issues) == 0,
            "chain_length": len(self.chain),
            "issues": issues,
            "verified_at": datetime.now().isoformat(),
        }

    def query(
        self,
        patient_id: str | None = None,
        actor_id: str | None = None,
        action: AuditAction | None = None,
        since_timestamp: float | None = None,
        until_timestamp: float | None = None,
        limit: int = 100,
    ) -> list[AuditRecord]:
        """Query audit records with filters."""
        results = []
        for record in reversed(self.chain):
            if len(results) >= limit:
                break
            if patient_id and record.patient_id != patient_id:
                continue
            if actor_id and record.actor_id != actor_id:
                continue
            if action and record.action != action:
                continue
            if since_timestamp and record.timestamp < since_timestamp:
                continue
            if until_timestamp and record.timestamp > until_timestamp:
                continue
            results.append(record)
        return results

    def get_patient_access_log(self, patient_id: str) -> list[dict[str, Any]]:
        """Get complete access log for a patient (HIPAA requirement)."""
        records = self.query(patient_id=patient_id)
        return [
            {
                "timestamp": datetime.fromtimestamp(r.timestamp).isoformat(),
                "action": r.action.value,
                "actor": r.actor_id,
                "role": r.actor_role,
                "resource": f"{r.resource_type}/{r.resource_id}",
                "ip_address": r.ip_address,
                "details": r.details,
            }
            for r in records
        ]

    def export_for_compliance(
        self,
        start: float | None = None,
        end: float | None = None,
    ) -> dict[str, Any]:
        """Export audit trail for regulatory compliance review."""
        records = self.query(since_timestamp=start, until_timestamp=end, limit=10000)

        action_counts: dict[str, int] = {}
        unique_actors: set[str] = set()
        unique_patients: set[str] = set()

        for r in records:
            action_counts[r.action.value] = action_counts.get(r.action.value, 0) + 1
            unique_actors.add(r.actor_id)
            if r.patient_id:
                unique_patients.add(r.patient_id)

        return {
            "period": {
                "start": datetime.fromtimestamp(start).isoformat() if start else "genesis",
                "end": datetime.fromtimestamp(end).isoformat() if end else "now",
            },
            "total_records": len(records),
            "action_summary": action_counts,
            "unique_actors": len(unique_actors),
            "unique_patients": len(unique_patients),
            "chain_integrity": self.verify_integrity(),
            "emergency_accesses": len([
                r for r in records if r.action == AuditAction.EMERGENCY_ACCESS
            ]),
            "guideline_overrides": len([
                r for r in records if r.action == AuditAction.GUIDELINE_OVERRIDE
            ]),
        }
