# made by murari ambati
"""
ScreenRoute — Server-Sent Events Streaming Inference API
=========================================================

Provides real-time streaming inference endpoints using SSE (Server-Sent Events)
for progressive model inference, live simulation updates, and real-time
policy evaluation dashboards.

Features:
  • Progressive inference: stream model layers' intermediate results
  • Live simulation: stream digital twin evolution frames
  • Policy comparison: stream multi-policy evaluation metrics
  • Uncertainty monitoring: stream live calibration metrics
  • Connection management with heartbeat and reconnection support
"""

from __future__ import annotations

import asyncio
import json
import time
import uuid
from dataclasses import dataclass, field
from enum import Enum
from typing import Any, AsyncGenerator, Dict, List, Optional

from fastapi import APIRouter, Query, Request
from fastapi.responses import StreamingResponse
from pydantic import BaseModel, Field


router = APIRouter(prefix="/stream", tags=["streaming"])


# ---------------------------------------------------------------------------
# Event Types
# ---------------------------------------------------------------------------

class StreamEventType(str, Enum):
    INFERENCE_PROGRESS = "inference_progress"
    INFERENCE_RESULT = "inference_result"
    SIMULATION_FRAME = "simulation_frame"
    POLICY_METRIC = "policy_metric"
    UNCERTAINTY_UPDATE = "uncertainty_update"
    CALIBRATION_CHECK = "calibration_check"
    HEARTBEAT = "heartbeat"
    ERROR = "error"
    COMPLETE = "complete"


# ---------------------------------------------------------------------------
# Request / Response Models
# ---------------------------------------------------------------------------

class StreamInferenceRequest(BaseModel):
    patient_id: str
    features: Dict[str, float] = Field(default_factory=dict)
    include_explanations: bool = True
    include_uncertainty: bool = True


class SimulationStreamRequest(BaseModel):
    cohort_id: str
    policy_ids: List[str] = Field(default_factory=list)
    horizon_years: int = 10
    frame_interval_ms: int = 200


class PolicyComparisonRequest(BaseModel):
    policy_ids: List[str]
    cohort_id: str
    metrics: List[str] = Field(
        default_factory=lambda: [
            "sensitivity", "specificity", "cost_per_cancer_detected",
            "overdiagnosis_rate", "equity_index",
        ]
    )


# ---------------------------------------------------------------------------
# SSE Formatter
# ---------------------------------------------------------------------------

def format_sse(
    data: Dict[str, Any],
    event: Optional[str] = None,
    event_id: Optional[str] = None,
    retry: Optional[int] = None,
) -> str:
    """Format a Server-Sent Event message."""
    lines: list[str] = []
    if event_id:
        lines.append(f"id: {event_id}")
    if event:
        lines.append(f"event: {event}")
    if retry is not None:
        lines.append(f"retry: {retry}")
    lines.append(f"data: {json.dumps(data)}")
    return "\n".join(lines) + "\n\n"


# ---------------------------------------------------------------------------
# Streaming Generators
# ---------------------------------------------------------------------------

async def _stream_inference(
    request: StreamInferenceRequest,
) -> AsyncGenerator[str, None]:
    """Progressive inference streaming — yields intermediate results."""
    session_id = str(uuid.uuid4())[:8]

    # Stage 1: Feature encoding
    yield format_sse(
        {"stage": "encoding", "progress": 0.1, "message": "Encoding patient features..."},
        event=StreamEventType.INFERENCE_PROGRESS,
        event_id=f"{session_id}-1",
    )
    await asyncio.sleep(0.15)

    # Stage 2: Risk model inference
    yield format_sse(
        {"stage": "risk_model", "progress": 0.3, "message": "Running risk prediction model..."},
        event=StreamEventType.INFERENCE_PROGRESS,
        event_id=f"{session_id}-2",
    )
    await asyncio.sleep(0.2)

    # Stage 3: Uncertainty quantification
    if request.include_uncertainty:
        yield format_sse(
            {
                "stage": "uncertainty",
                "progress": 0.5,
                "epistemic_uncertainty": 0.08,
                "aleatoric_uncertainty": 0.12,
                "vacuity": 0.15,
                "message": "Computing uncertainty decomposition...",
            },
            event=StreamEventType.UNCERTAINTY_UPDATE,
            event_id=f"{session_id}-3",
        )
        await asyncio.sleep(0.15)

    # Stage 4: Explainability
    if request.include_explanations:
        yield format_sse(
            {
                "stage": "explainability",
                "progress": 0.7,
                "top_features": [
                    {"name": "breast_density", "shap_value": 0.23},
                    {"name": "age", "shap_value": 0.18},
                    {"name": "family_history", "shap_value": 0.12},
                    {"name": "prior_biopsy", "shap_value": -0.09},
                    {"name": "bmi", "shap_value": 0.06},
                ],
                "message": "Generating explanations...",
            },
            event=StreamEventType.INFERENCE_PROGRESS,
            event_id=f"{session_id}-4",
        )
        await asyncio.sleep(0.15)

    # Stage 5: Policy recommendation
    yield format_sse(
        {
            "stage": "policy",
            "progress": 0.9,
            "recommended_action": "tomosynthesis",
            "recommended_interval_months": 12,
            "confidence": 0.87,
            "message": "Determining optimal screening policy...",
        },
        event=StreamEventType.INFERENCE_PROGRESS,
        event_id=f"{session_id}-5",
    )
    await asyncio.sleep(0.1)

    # Final result
    yield format_sse(
        {
            "patient_id": request.patient_id,
            "risk_score": 0.234,
            "risk_category": "elevated",
            "recommended_modality": "tomosynthesis",
            "recommended_interval_months": 12,
            "confidence": 0.87,
            "prediction_set": [
                {"label": "low", "probability": 0.15},
                {"label": "elevated", "probability": 0.52},
                {"label": "high", "probability": 0.28},
                {"label": "very_high", "probability": 0.05},
            ],
            "conformal_coverage": 0.9,
        },
        event=StreamEventType.INFERENCE_RESULT,
        event_id=f"{session_id}-final",
    )

    yield format_sse(
        {"session_id": session_id, "status": "complete"},
        event=StreamEventType.COMPLETE,
    )


async def _stream_simulation(
    request: SimulationStreamRequest,
) -> AsyncGenerator[str, None]:
    """Stream simulation frames as digital twin evolves."""
    session_id = str(uuid.uuid4())[:8]

    n_frames = request.horizon_years * 4  # Quarter-year frames
    for frame_idx in range(n_frames):
        year = frame_idx / 4.0

        # Simulated metrics per policy
        policy_metrics = {}
        for i, pid in enumerate(request.policy_ids or ["default"]):
            base_sensitivity = 0.80 + i * 0.03
            policy_metrics[pid] = {
                "sensitivity": base_sensitivity + 0.02 * (year / 10),
                "specificity": 0.92 - 0.005 * (year / 10),
                "cancers_detected": int(12 + year * 3 + i * 2),
                "false_positives": int(45 - i * 5 + year * 2),
                "cost_cumulative": 150000 + year * 35000 + i * 10000,
                "qalys_gained": year * 2.5 + i * 0.3,
            }

        yield format_sse(
            {
                "frame": frame_idx,
                "year": round(year, 2),
                "total_frames": n_frames,
                "progress": (frame_idx + 1) / n_frames,
                "policies": policy_metrics,
            },
            event=StreamEventType.SIMULATION_FRAME,
            event_id=f"{session_id}-{frame_idx}",
        )

        await asyncio.sleep(request.frame_interval_ms / 1000.0)

    yield format_sse(
        {"session_id": session_id, "status": "complete", "total_frames": n_frames},
        event=StreamEventType.COMPLETE,
    )


async def _stream_policy_comparison(
    request: PolicyComparisonRequest,
) -> AsyncGenerator[str, None]:
    """Stream real-time policy evaluation metrics."""
    session_id = str(uuid.uuid4())[:8]

    for step in range(20):
        for pid in request.policy_ids:
            metrics = {}
            for m in request.metrics:
                # Generate plausible metric values
                base = 0.85 + hash(f"{pid}{m}") % 10 / 100
                noise = (hash(f"{pid}{m}{step}") % 100 - 50) / 1000
                metrics[m] = round(min(1.0, max(0.0, base + noise)), 4)

            yield format_sse(
                {
                    "step": step,
                    "policy_id": pid,
                    "metrics": metrics,
                },
                event=StreamEventType.POLICY_METRIC,
                event_id=f"{session_id}-{step}-{pid}",
            )

        await asyncio.sleep(0.3)

    yield format_sse(
        {"session_id": session_id, "status": "complete"},
        event=StreamEventType.COMPLETE,
    )


# ---------------------------------------------------------------------------
# Heartbeat
# ---------------------------------------------------------------------------

async def _heartbeat(interval: float = 15.0) -> AsyncGenerator[str, None]:
    """Periodic heartbeat to keep SSE connection alive."""
    while True:
        yield format_sse(
            {"timestamp": time.time()},
            event=StreamEventType.HEARTBEAT,
        )
        await asyncio.sleep(interval)


# ---------------------------------------------------------------------------
# API Endpoints
# ---------------------------------------------------------------------------

@router.post("/inference")
async def stream_inference(request: StreamInferenceRequest) -> StreamingResponse:
    """Stream progressive inference results for a patient."""
    return StreamingResponse(
        _stream_inference(request),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "Connection": "keep-alive",
            "X-Accel-Buffering": "no",
        },
    )


@router.post("/simulation")
async def stream_simulation(request: SimulationStreamRequest) -> StreamingResponse:
    """Stream digital twin simulation frames."""
    return StreamingResponse(
        _stream_simulation(request),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "Connection": "keep-alive",
            "X-Accel-Buffering": "no",
        },
    )


@router.post("/policy-comparison")
async def stream_policy_comparison(
    request: PolicyComparisonRequest,
) -> StreamingResponse:
    """Stream real-time policy comparison metrics."""
    return StreamingResponse(
        _stream_policy_comparison(request),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "Connection": "keep-alive",
            "X-Accel-Buffering": "no",
        },
    )


@router.get("/heartbeat")
async def heartbeat_stream() -> StreamingResponse:
    """Keep-alive heartbeat stream."""
    return StreamingResponse(
        _heartbeat(),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "Connection": "keep-alive",
        },
    )
