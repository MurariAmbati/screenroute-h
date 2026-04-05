# made by murari ambati
"""
HL7 v2 ADT (Admit/Discharge/Transfer) message integration.

Parses HL7 v2.x ADT messages for patient demographic data
and triggers appropriate FHIR resource creation/update workflows.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime
from typing import Any


@dataclass
class HL7Segment:
    """Single HL7 v2 segment."""
    segment_type: str
    fields: list[str]

    def get_field(self, index: int, component: int = 0) -> str:
        if index >= len(self.fields):
            return ""
        field = self.fields[index]
        if component > 0:
            components = field.split("^")
            return components[component - 1] if component <= len(components) else ""
        return field


@dataclass
class HL7Message:
    """Parsed HL7 v2 message."""
    raw: str
    segments: list[HL7Segment] = field(default_factory=list)
    message_type: str = ""
    trigger_event: str = ""
    message_control_id: str = ""
    timestamp: str = ""

    def get_segment(self, segment_type: str) -> HL7Segment | None:
        for seg in self.segments:
            if seg.segment_type == segment_type:
                return seg
        return None

    def get_all_segments(self, segment_type: str) -> list[HL7Segment]:
        return [s for s in self.segments if s.segment_type == segment_type]


@dataclass
class PatientDemographics:
    patient_id: str = ""
    family_name: str = ""
    given_name: str = ""
    date_of_birth: str = ""
    sex: str = ""
    race: str = ""
    ethnicity: str = ""
    address: dict[str, str] = field(default_factory=dict)
    phone: str = ""
    ssn: str = ""
    mrn: str = ""
    insurance: dict[str, str] = field(default_factory=dict)


class HL7v2Parser:
    """Parse HL7 v2.x messages."""

    FIELD_SEPARATOR = "|"
    COMPONENT_SEPARATOR = "^"

    def parse(self, raw_message: str) -> HL7Message:
        lines = raw_message.strip().split("\r")
        if not lines:
            lines = raw_message.strip().split("\n")

        segments = []
        for line in lines:
            line = line.strip()
            if not line:
                continue

            if line.startswith("MSH"):
                # MSH segment: field separator is the 4th character
                fields = [line[:3]] + line[4:].split(self.FIELD_SEPARATOR)
            else:
                fields = line.split(self.FIELD_SEPARATOR)

            seg = HL7Segment(
                segment_type=fields[0] if fields else "",
                fields=fields[1:] if len(fields) > 1 else [],
            )
            segments.append(seg)

        msg = HL7Message(raw=raw_message, segments=segments)

        msh = msg.get_segment("MSH")
        if msh:
            msg_type_field = msh.get_field(8)
            parts = msg_type_field.split("^")
            msg.message_type = parts[0] if parts else ""
            msg.trigger_event = parts[1] if len(parts) > 1 else ""
            msg.message_control_id = msh.get_field(9)
            msg.timestamp = msh.get_field(6)

        return msg

    def extract_demographics(self, message: HL7Message) -> PatientDemographics:
        pid = message.get_segment("PID")
        if not pid:
            return PatientDemographics()

        demo = PatientDemographics()
        demo.patient_id = pid.get_field(2)
        demo.mrn = pid.get_field(3, component=1)

        # PID-5: Patient Name (Family^Given^Middle^Suffix^Prefix)
        demo.family_name = pid.get_field(4, component=1)
        demo.given_name = pid.get_field(4, component=2)

        demo.date_of_birth = pid.get_field(6)
        demo.sex = pid.get_field(7)
        demo.race = pid.get_field(9)

        # PID-11: Address
        addr = pid.get_field(10)
        if addr:
            parts = addr.split("^")
            demo.address = {
                "street": parts[0] if parts else "",
                "city": parts[2] if len(parts) > 2 else "",
                "state": parts[3] if len(parts) > 3 else "",
                "zip": parts[4] if len(parts) > 4 else "",
            }

        demo.phone = pid.get_field(12)
        demo.ethnicity = pid.get_field(21)

        return demo


class ADTEventProcessor:
    """Process ADT events and map to FHIR workflows."""

    ADT_EVENTS = {
        "A01": "admit",
        "A02": "transfer",
        "A03": "discharge",
        "A04": "register",
        "A08": "update_demographics",
        "A28": "add_patient",
        "A31": "update_patient",
        "A40": "merge_patient",
    }

    def __init__(self):
        self._parser = HL7v2Parser()

    async def process_message(self, raw_hl7: str) -> dict[str, Any]:
        message = self._parser.parse(raw_hl7)
        demographics = self._parser.extract_demographics(message)
        event_type = self.ADT_EVENTS.get(message.trigger_event, "unknown")

        result: dict[str, Any] = {
            "message_type": message.message_type,
            "trigger_event": message.trigger_event,
            "event_type": event_type,
            "message_id": message.message_control_id,
            "patient": {
                "id": demographics.patient_id,
                "mrn": demographics.mrn,
                "name": f"{demographics.given_name} {demographics.family_name}",
                "dob": demographics.date_of_birth,
                "sex": demographics.sex,
            },
            "actions": [],
        }

        if event_type in ("admit", "register", "add_patient"):
            result["actions"].append("create_fhir_patient")
            result["actions"].append("check_screening_eligibility")
        elif event_type == "update_demographics":
            result["actions"].append("update_fhir_patient")
            result["actions"].append("recalculate_risk")
        elif event_type == "merge_patient":
            result["actions"].append("merge_fhir_patients")

        return result
