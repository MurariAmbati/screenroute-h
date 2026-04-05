# made by murari ambati
"""
Discrete Event Simulation (DES) engine for breast cancer screening.

Models the screening process as a series of discrete events:
appointments, tests, results, follow-ups, diagnoses, treatments.
Supports resource constraints, queuing, and scheduling optimization.
"""

from __future__ import annotations

import heapq
import uuid
from dataclasses import dataclass, field
from enum import Enum
from typing import Any, Callable


class EventType(str, Enum):
    SCREENING_SCHEDULED = "screening_scheduled"
    SCREENING_PERFORMED = "screening_performed"
    RESULT_AVAILABLE = "result_available"
    CALLBACK_INITIATED = "callback_initiated"
    DIAGNOSTIC_WORKUP = "diagnostic_workup"
    BIOPSY_PERFORMED = "biopsy_performed"
    BIOPSY_RESULT = "biopsy_result"
    DIAGNOSIS = "diagnosis"
    TREATMENT_START = "treatment_start"
    TREATMENT_END = "treatment_end"
    FOLLOW_UP = "follow_up"
    RISK_REASSESSMENT = "risk_reassessment"
    PATIENT_ARRIVAL = "patient_arrival"
    RESOURCE_AVAILABLE = "resource_available"
    NATURAL_HISTORY_TRANSITION = "natural_history_transition"


@dataclass(order=True)
class SimEvent:
    time: float
    priority: int = 0
    event_id: str = field(default_factory=lambda: str(uuid.uuid4()), compare=False)
    event_type: EventType = field(default=EventType.SCREENING_SCHEDULED, compare=False)
    patient_id: str = field(default="", compare=False)
    data: dict[str, Any] = field(default_factory=dict, compare=False)


@dataclass
class Resource:
    name: str
    capacity: int
    available: int
    queue: list[str] = field(default_factory=list)
    utilization_log: list[tuple[float, int]] = field(default_factory=list)

    @property
    def utilization_rate(self) -> float:
        if not self.utilization_log:
            return 0.0
        total_time = self.utilization_log[-1][0] - self.utilization_log[0][0] if len(self.utilization_log) > 1 else 1.0
        busy_time = sum(
            (self.utilization_log[i + 1][0] - self.utilization_log[i][0]) * (1 - self.utilization_log[i][1] / self.capacity)
            for i in range(len(self.utilization_log) - 1)
        )
        return busy_time / total_time if total_time > 0 else 0.0


@dataclass
class DESStatistics:
    total_screenings: int = 0
    total_callbacks: int = 0
    total_biopsies: int = 0
    total_diagnoses: int = 0
    cancers_detected: int = 0
    interval_cancers: int = 0
    false_positives: int = 0
    true_negatives: int = 0
    mean_wait_time: float = 0.0
    resource_utilization: dict[str, float] = field(default_factory=dict)
    throughput_per_day: float = 0.0
    event_counts: dict[str, int] = field(default_factory=dict)


class DiscreteEventSimulator:
    """
    Discrete event simulation engine for screening clinic operations.
    
    Models:
    - Patient flow through screening pipeline
    - Resource constraints (mammography machines, radiologists, biopsy suites)
    - Queuing and wait times
    - Scheduling policies
    - Natural history disease progression
    """

    def __init__(self, seed: int = 42):
        self._event_queue: list[SimEvent] = []
        self._current_time: float = 0.0
        self._resources: dict[str, Resource] = {}
        self._patients: dict[str, dict] = {}
        self._handlers: dict[EventType, Callable] = {}
        self._stats = DESStatistics()
        self._event_log: list[SimEvent] = []
        self._rng = __import__("random").Random(seed)
        self._max_time: float = 365.0 * 30  # 30 years default

    def add_resource(self, name: str, capacity: int) -> None:
        self._resources[name] = Resource(name=name, capacity=capacity, available=capacity)

    def register_handler(self, event_type: EventType, handler: Callable) -> None:
        self._handlers[event_type] = handler

    def schedule_event(
        self,
        event_type: EventType,
        time: float,
        patient_id: str = "",
        data: dict | None = None,
        priority: int = 0,
    ) -> SimEvent:
        event = SimEvent(
            time=time,
            priority=priority,
            event_type=event_type,
            patient_id=patient_id,
            data=data or {},
        )
        heapq.heappush(self._event_queue, event)
        return event

    def request_resource(self, resource_name: str, patient_id: str) -> bool:
        res = self._resources.get(resource_name)
        if not res:
            return False
        if res.available > 0:
            res.available -= 1
            res.utilization_log.append((self._current_time, res.available))
            return True
        res.queue.append(patient_id)
        return False

    def release_resource(self, resource_name: str) -> str | None:
        res = self._resources.get(resource_name)
        if not res:
            return None
        if res.queue:
            next_patient = res.queue.pop(0)
            res.utilization_log.append((self._current_time, res.available))
            return next_patient
        res.available += 1
        res.utilization_log.append((self._current_time, res.available))
        return None

    def run(self, max_time: float | None = None) -> DESStatistics:
        if max_time:
            self._max_time = max_time

        while self._event_queue:
            event = heapq.heappop(self._event_queue)
            if event.time > self._max_time:
                break

            self._current_time = event.time
            self._event_log.append(event)

            event_type_name = event.event_type.value
            self._stats.event_counts[event_type_name] = (
                self._stats.event_counts.get(event_type_name, 0) + 1
            )

            handler = self._handlers.get(event.event_type)
            if handler:
                handler(self, event)

        # Compute final statistics
        for name, res in self._resources.items():
            self._stats.resource_utilization[name] = res.utilization_rate

        if self._current_time > 0:
            self._stats.throughput_per_day = (
                self._stats.total_screenings / (self._current_time / 365)
            )

        return self._stats

    @property
    def current_time(self) -> float:
        return self._current_time

    @property
    def statistics(self) -> DESStatistics:
        return self._stats


def setup_screening_clinic(
    simulator: DiscreteEventSimulator,
    n_mammo_machines: int = 4,
    n_radiologists: int = 3,
    n_biopsy_suites: int = 1,
) -> None:
    """Configure a screening clinic with standard resources."""
    simulator.add_resource("mammography_machine", n_mammo_machines)
    simulator.add_resource("radiologist", n_radiologists)
    simulator.add_resource("biopsy_suite", n_biopsy_suites)
    simulator.add_resource("genetic_counselor", 1)
    simulator.add_resource("mri_scanner", 1)
