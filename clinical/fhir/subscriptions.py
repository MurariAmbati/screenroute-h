# made by murari ambati
"""
FHIR Subscription management for real-time clinical data updates.

Implements R5-style topic-based subscriptions with WebSocket, 
webhook, and email notification channels for screening results,
risk changes, and care plan updates.
"""

from __future__ import annotations

import uuid
from datetime import datetime, timezone
from enum import Enum
from typing import Any, Callable

from pydantic import BaseModel, Field


class SubscriptionStatus(str, Enum):
    REQUESTED = "requested"
    ACTIVE = "active"
    ERROR = "error"
    OFF = "off"


class SubscriptionChannel(str, Enum):
    REST_HOOK = "rest-hook"
    WEBSOCKET = "websocket"
    EMAIL = "email"
    MESSAGE = "message"


class SubscriptionTopic(str, Enum):
    SCREENING_RESULT = "screening-result-available"
    RISK_ASSESSMENT_UPDATE = "risk-assessment-updated"
    CARE_PLAN_MODIFIED = "care-plan-modified"
    DIAGNOSTIC_REPORT = "diagnostic-report-created"
    IMAGING_STUDY = "imaging-study-completed"
    CONSENT_CHANGED = "consent-status-changed"
    PATIENT_ADMITTED = "patient-admission"
    OBSERVATION_CREATED = "observation-created"
    TASK_ASSIGNED = "task-assigned"
    APPOINTMENT_SCHEDULED = "appointment-scheduled"


class SubscriptionFilter(BaseModel):
    resource_type: str
    filter_parameter: str
    modifier: str = "="
    value: str


class FHIRSubscription(BaseModel):
    subscription_id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    topic: SubscriptionTopic
    status: SubscriptionStatus = SubscriptionStatus.REQUESTED
    channel_type: SubscriptionChannel = SubscriptionChannel.REST_HOOK
    endpoint: str = ""
    filters: list[SubscriptionFilter] = Field(default_factory=list)
    headers: dict[str, str] = Field(default_factory=dict)
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    timeout: int = 86400  # seconds
    max_retries: int = 3
    payload_content: str = "application/fhir+json"
    subscriber_id: str = ""

    def to_fhir_resource(self) -> dict:
        return {
            "resourceType": "Subscription",
            "id": self.subscription_id,
            "status": self.status.value,
            "topic": f"https://screenroute.org/SubscriptionTopic/{self.topic.value}",
            "channelType": {"code": self.channel_type.value},
            "endpoint": self.endpoint,
            "filterBy": [
                {
                    "resourceType": f.resource_type,
                    "filterParameter": f.filter_parameter,
                    "modifier": f.modifier,
                    "value": f.value,
                }
                for f in self.filters
            ],
            "content": self.payload_content,
            "timeout": self.timeout,
        }


class SubscriptionManager:
    """Manage FHIR Subscriptions lifecycle and event delivery."""

    def __init__(self):
        self._subscriptions: dict[str, FHIRSubscription] = {}
        self._topic_handlers: dict[SubscriptionTopic, list[str]] = {}
        self._retry_counts: dict[str, int] = {}

    async def create_subscription(
        self,
        topic: SubscriptionTopic,
        channel: SubscriptionChannel,
        endpoint: str,
        subscriber_id: str,
        filters: list[SubscriptionFilter] | None = None,
    ) -> FHIRSubscription:
        sub = FHIRSubscription(
            topic=topic,
            channel_type=channel,
            endpoint=endpoint,
            subscriber_id=subscriber_id,
            filters=filters or [],
            status=SubscriptionStatus.ACTIVE,
        )
        self._subscriptions[sub.subscription_id] = sub

        if topic not in self._topic_handlers:
            self._topic_handlers[topic] = []
        self._topic_handlers[topic].append(sub.subscription_id)

        return sub

    async def deactivate_subscription(self, subscription_id: str) -> bool:
        sub = self._subscriptions.get(subscription_id)
        if sub:
            sub.status = SubscriptionStatus.OFF
            return True
        return False

    async def notify_subscribers(
        self,
        topic: SubscriptionTopic,
        resource: dict,
    ) -> list[dict]:
        """Deliver notifications to all subscribers of a topic."""
        results = []
        sub_ids = self._topic_handlers.get(topic, [])

        for sid in sub_ids:
            sub = self._subscriptions.get(sid)
            if not sub or sub.status != SubscriptionStatus.ACTIVE:
                continue

            if not self._matches_filters(sub, resource):
                continue

            delivery_result = await self._deliver(sub, resource)
            results.append({
                "subscription_id": sid,
                "status": "delivered" if delivery_result else "failed",
            })

        return results

    def _matches_filters(self, sub: FHIRSubscription, resource: dict) -> bool:
        for f in sub.filters:
            if resource.get("resourceType") != f.resource_type:
                return False
            value = resource.get(f.filter_parameter)
            if f.modifier == "=" and str(value) != f.value:
                return False
        return True

    async def _deliver(self, sub: FHIRSubscription, resource: dict) -> bool:
        # In production: HTTP POST/WebSocket/email delivery
        return True

    async def get_active_subscriptions(
        self,
        topic: SubscriptionTopic | None = None,
        subscriber_id: str | None = None,
    ) -> list[FHIRSubscription]:
        subs = list(self._subscriptions.values())
        subs = [s for s in subs if s.status == SubscriptionStatus.ACTIVE]
        if topic:
            subs = [s for s in subs if s.topic == topic]
        if subscriber_id:
            subs = [s for s in subs if s.subscriber_id == subscriber_id]
        return subs
