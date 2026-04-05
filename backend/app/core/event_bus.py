# made by murari ambati
"""
In-process async event bus for domain events.

Enables loose coupling between services via publish-subscribe pattern.
Supports event sourcing, replay, and dead-letter handling.
"""

from __future__ import annotations

import asyncio
import logging
import traceback
import uuid
from collections import defaultdict
from datetime import datetime, timezone
from dataclasses import dataclass, field
from enum import Enum
from typing import Any, Awaitable, Callable

logger = logging.getLogger(__name__)

EventHandler = Callable[["DomainEvent"], Awaitable[None]]


class EventType(str, Enum):
    # Patient lifecycle
    PATIENT_CREATED = "patient.created"
    PATIENT_UPDATED = "patient.updated"
    PATIENT_RISK_COMPUTED = "patient.risk_computed"
    PATIENT_RISK_CHANGED = "patient.risk_changed"

    # Screening
    SCREENING_SCHEDULED = "screening.scheduled"
    SCREENING_COMPLETED = "screening.completed"
    SCREENING_RECALLED = "screening.recalled"
    SCREENING_RESULT_AVAILABLE = "screening.result_available"

    # Simulation
    SIMULATION_STARTED = "simulation.started"
    SIMULATION_PROGRESS = "simulation.progress"
    SIMULATION_COMPLETED = "simulation.completed"
    SIMULATION_FAILED = "simulation.failed"

    # Imaging
    DICOM_RECEIVED = "imaging.dicom_received"
    DICOM_PROCESSED = "imaging.dicom_processed"
    AI_ANALYSIS_COMPLETED = "imaging.ai_analysis_completed"
    AI_OVERLAY_GENERATED = "imaging.ai_overlay_generated"

    # Clinical
    CDS_HOOK_TRIGGERED = "clinical.cds_hook_triggered"
    CDS_CARD_GENERATED = "clinical.cds_card_generated"
    GUIDELINE_RECOMMENDATION = "clinical.guideline_recommendation"
    FHIR_RESOURCE_SYNCED = "clinical.fhir_resource_synced"

    # Policy
    POLICY_OPTIMIZED = "policy.optimized"
    POLICY_RECOMMENDATION_GENERATED = "policy.recommendation_generated"
    PARETO_FRONTIER_COMPUTED = "policy.pareto_frontier_computed"

    # System
    CACHE_INVALIDATED = "system.cache_invalidated"
    MODEL_RELOADED = "system.model_reloaded"
    DRIFT_DETECTED = "system.drift_detected"
    HEALTH_CHECK_FAILED = "system.health_check_failed"


@dataclass
class DomainEvent:
    event_type: EventType
    payload: dict[str, Any]
    event_id: str = field(default_factory=lambda: str(uuid.uuid4()))
    timestamp: datetime = field(default_factory=lambda: datetime.now(timezone.utc))
    source: str = "screenroute"
    correlation_id: str | None = None
    causation_id: str | None = None
    metadata: dict[str, Any] = field(default_factory=dict)
    version: int = 1


@dataclass
class DeadLetterEntry:
    event: DomainEvent
    handler_name: str
    error: str
    traceback: str
    failed_at: datetime = field(default_factory=lambda: datetime.now(timezone.utc))
    retry_count: int = 0


class EventBus:
    """Async in-process event bus with dead-letter queue and replay."""

    def __init__(self, max_dead_letters: int = 1000, max_retry: int = 3):
        self._handlers: dict[EventType, list[EventHandler]] = defaultdict(list)
        self._wildcard_handlers: list[EventHandler] = []
        self._event_store: list[DomainEvent] = []
        self._dead_letters: list[DeadLetterEntry] = []
        self._max_dead_letters = max_dead_letters
        self._max_retry = max_retry
        self._event_count = 0

    def subscribe(self, event_type: EventType, handler: EventHandler) -> None:
        self._handlers[event_type].append(handler)

    def subscribe_all(self, handler: EventHandler) -> None:
        self._wildcard_handlers.append(handler)

    def unsubscribe(self, event_type: EventType, handler: EventHandler) -> None:
        self._handlers[event_type] = [
            h for h in self._handlers[event_type] if h is not handler
        ]

    async def publish(self, event: DomainEvent) -> None:
        """Publish an event to all subscribers. Errors go to dead-letter queue."""
        self._event_store.append(event)
        self._event_count += 1

        handlers = list(self._handlers.get(event.event_type, []))
        handlers.extend(self._wildcard_handlers)

        for handler in handlers:
            try:
                await handler(event)
            except Exception as e:
                logger.error(
                    "Event handler %s failed for %s: %s",
                    handler.__name__,
                    event.event_type.value,
                    e,
                )
                self._dead_letters.append(
                    DeadLetterEntry(
                        event=event,
                        handler_name=handler.__name__,
                        error=str(e),
                        traceback=traceback.format_exc(),
                    )
                )
                if len(self._dead_letters) > self._max_dead_letters:
                    self._dead_letters.pop(0)

    async def publish_many(self, events: list[DomainEvent]) -> None:
        for event in events:
            await self.publish(event)

    async def replay(
        self,
        event_type: EventType | None = None,
        since: datetime | None = None,
        handler: EventHandler | None = None,
    ) -> int:
        """Replay historical events. For event sourcing and recovery."""
        replayed = 0
        for event in self._event_store:
            if event_type and event.event_type != event_type:
                continue
            if since and event.timestamp < since:
                continue
            if handler:
                await handler(event)
            else:
                await self.publish(event)
            replayed += 1
        return replayed

    async def retry_dead_letters(self, max_retries: int | None = None) -> int:
        """Retry failed events from the dead-letter queue."""
        max_r = max_retries or self._max_retry
        retried = 0
        remaining = []
        for entry in self._dead_letters:
            if entry.retry_count < max_r:
                entry.retry_count += 1
                try:
                    handlers = self._handlers.get(entry.event.event_type, [])
                    target = next(
                        (h for h in handlers if h.__name__ == entry.handler_name),
                        None,
                    )
                    if target:
                        await target(entry.event)
                        retried += 1
                        continue
                except Exception:
                    pass
            remaining.append(entry)
        self._dead_letters = remaining
        return retried

    @property
    def stats(self) -> dict:
        return {
            "total_events_published": self._event_count,
            "event_store_size": len(self._event_store),
            "dead_letter_count": len(self._dead_letters),
            "active_subscriptions": sum(
                len(h) for h in self._handlers.values()
            )
            + len(self._wildcard_handlers),
        }
