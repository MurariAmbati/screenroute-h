# made by murari ambati
"""
Notification and alert system for screening reminders and clinical alerts.

Multi-channel notifications: in-app, email templates, FHIR Communication,
and CDS Hook cards. Supports scheduling, batching, and preference management.
"""

from __future__ import annotations

import uuid
from datetime import datetime, timedelta, timezone
from enum import Enum
from typing import Any

from pydantic import BaseModel, Field


class NotificationChannel(str, Enum):
    IN_APP = "in_app"
    EMAIL = "email"
    FHIR_COMMUNICATION = "fhir_communication"
    CDS_HOOK = "cds_hook"
    PUSH = "push"


class NotificationPriority(str, Enum):
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"
    URGENT = "urgent"


class NotificationType(str, Enum):
    SCREENING_DUE = "screening_due"
    SCREENING_OVERDUE = "screening_overdue"
    RESULT_AVAILABLE = "result_available"
    RISK_CHANGE = "risk_change"
    FOLLOW_UP_NEEDED = "follow_up_needed"
    APPOINTMENT_REMINDER = "appointment_reminder"
    POLICY_UPDATE = "policy_update"
    CONSENT_EXPIRING = "consent_expiring"
    SIMULATION_COMPLETE = "simulation_complete"
    GENETIC_RESULT_READY = "genetic_result_ready"
    GUIDELINE_UPDATE = "guideline_update"
    EQUITY_ALERT = "equity_alert"


class Notification(BaseModel):
    notification_id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    type: NotificationType
    priority: NotificationPriority = NotificationPriority.MEDIUM
    channels: list[NotificationChannel] = Field(
        default_factory=lambda: [NotificationChannel.IN_APP]
    )
    recipient_id: str
    recipient_role: str = "patient"
    title: str
    body: str
    action_url: str | None = None
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    scheduled_for: datetime | None = None
    sent_at: datetime | None = None
    read_at: datetime | None = None
    dismissed_at: datetime | None = None
    metadata: dict[str, Any] = Field(default_factory=dict)


class NotificationPreferences(BaseModel):
    user_id: str
    enabled_channels: dict[str, list[NotificationChannel]] = Field(
        default_factory=lambda: {
            nt.value: [NotificationChannel.IN_APP]
            for nt in NotificationType
        }
    )
    quiet_hours_start: int | None = 22  # 10 PM
    quiet_hours_end: int | None = 8  # 8 AM
    digest_mode: bool = False  # Batch low-priority into daily digest
    language: str = "en"


NOTIFICATION_TEMPLATES = {
    NotificationType.SCREENING_DUE: {
        "title": "Screening Mammogram Due",
        "body": "Your screening mammogram is scheduled for {scheduled_date}. "
        "Based on your risk profile, {guideline} recommends screening every "
        "{interval_months} months.",
    },
    NotificationType.SCREENING_OVERDUE: {
        "title": "Screening Mammogram Overdue",
        "body": "You are {months_overdue} months overdue for your screening mammogram. "
        "Please schedule your appointment. Last screening: {last_screening_date}.",
    },
    NotificationType.RESULT_AVAILABLE: {
        "title": "Screening Results Available",
        "body": "Your screening mammogram results from {exam_date} are now available. "
        "Result: {birads_category}.",
    },
    NotificationType.RISK_CHANGE: {
        "title": "Risk Assessment Updated",
        "body": "Your breast cancer risk assessment has been updated. "
        "New 5-year risk: {five_year_risk}% (previously {previous_risk}%). "
        "This may affect your recommended screening schedule.",
    },
    NotificationType.FOLLOW_UP_NEEDED: {
        "title": "Follow-Up Recommended",
        "body": "Based on your recent screening result ({birads_category}), "
        "a follow-up {follow_up_type} is recommended within {timeframe}.",
    },
    NotificationType.GENETIC_RESULT_READY: {
        "title": "Genetic Test Results Available",
        "body": "Your {test_type} results are now available. "
        "Please schedule a genetic counseling appointment to review your results.",
    },
}


class NotificationService:
    """Multi-channel notification service."""

    def __init__(self):
        self._notifications: dict[str, list[Notification]] = {}
        self._preferences: dict[str, NotificationPreferences] = {}
        self._scheduled: list[Notification] = []

    async def send(
        self,
        type: NotificationType,
        recipient_id: str,
        template_vars: dict[str, Any] | None = None,
        channels: list[NotificationChannel] | None = None,
        priority: NotificationPriority = NotificationPriority.MEDIUM,
        schedule_for: datetime | None = None,
    ) -> Notification:
        template = NOTIFICATION_TEMPLATES.get(type, {"title": type.value, "body": ""})
        vars = template_vars or {}

        notification = Notification(
            type=type,
            priority=priority,
            channels=channels or [NotificationChannel.IN_APP],
            recipient_id=recipient_id,
            title=template["title"].format_map(vars) if vars else template["title"],
            body=template["body"].format_map(vars) if vars else template["body"],
            scheduled_for=schedule_for,
            metadata=vars,
        )

        if schedule_for and schedule_for > datetime.now(timezone.utc):
            self._scheduled.append(notification)
        else:
            notification.sent_at = datetime.now(timezone.utc)
            if recipient_id not in self._notifications:
                self._notifications[recipient_id] = []
            self._notifications[recipient_id].append(notification)

        return notification

    async def get_unread(self, user_id: str) -> list[Notification]:
        all_notifs = self._notifications.get(user_id, [])
        return [n for n in all_notifs if n.read_at is None and n.dismissed_at is None]

    async def mark_read(self, notification_id: str, user_id: str) -> bool:
        for n in self._notifications.get(user_id, []):
            if n.notification_id == notification_id:
                n.read_at = datetime.now(timezone.utc)
                return True
        return False

    async def schedule_screening_reminders(
        self,
        patient_id: str,
        next_screening_date: datetime,
        interval_months: int,
    ) -> list[Notification]:
        reminders = []
        # 30 days before
        reminders.append(
            await self.send(
                type=NotificationType.SCREENING_DUE,
                recipient_id=patient_id,
                template_vars={
                    "scheduled_date": next_screening_date.strftime("%B %d, %Y"),
                    "interval_months": interval_months,
                    "guideline": "ScreenRoute",
                },
                schedule_for=next_screening_date - timedelta(days=30),
            )
        )
        # 7 days before
        reminders.append(
            await self.send(
                type=NotificationType.APPOINTMENT_REMINDER,
                recipient_id=patient_id,
                priority=NotificationPriority.HIGH,
                schedule_for=next_screening_date - timedelta(days=7),
            )
        )
        return reminders
