# made by murari ambati
"""
Model registry and versioning system.

Tracks model versions, training runs, performance metrics,
and manages model lifecycle (staging, production, archived).
"""

from __future__ import annotations

import hashlib
import uuid
from dataclasses import dataclass, field
from datetime import datetime, timezone
from enum import Enum
from pathlib import Path
from typing import Any


class ModelStage(str, Enum):
    DEVELOPMENT = "development"
    STAGING = "staging"
    PRODUCTION = "production"
    ARCHIVED = "archived"
    REJECTED = "rejected"


class ModelType(str, Enum):
    RISK_BCSC = "risk_bcsc"
    RISK_GAIL = "risk_gail"
    RISK_TYRER_CUZICK = "risk_tyrer_cuzick"
    RISK_ENSEMBLE = "risk_ensemble"
    RISK_PRS = "risk_polygenic"
    RISK_SURVIVAL = "risk_survival"
    RISK_TEMPORAL = "risk_temporal"
    IMAGING_DENSITY = "imaging_density"
    IMAGING_LESION = "imaging_lesion"
    IMAGING_RISK = "imaging_risk"
    POLICY_POMDP = "policy_pomdp"
    POLICY_MCTS = "policy_mcts"
    POLICY_RLHF = "policy_rlhf"
    CAUSAL_DAG = "causal_dag"
    CAUSAL_GNN = "causal_gnn"
    NLP_REPORT = "nlp_report"
    NLP_CLINICAL = "nlp_clinical"
    WORLD_MODEL = "world_model"
    CALIBRATION = "calibration"
    XAI_EXPLAINER = "xai_explainer"


@dataclass
class TrainingRun:
    run_id: str = field(default_factory=lambda: str(uuid.uuid4()))
    started_at: datetime = field(default_factory=lambda: datetime.now(timezone.utc))
    completed_at: datetime | None = None
    hyperparameters: dict[str, Any] = field(default_factory=dict)
    dataset_info: dict[str, Any] = field(default_factory=dict)
    metrics: dict[str, float] = field(default_factory=dict)
    hardware: str = ""
    duration_seconds: float = 0
    status: str = "running"


@dataclass
class ModelVersion:
    version_id: str = field(default_factory=lambda: str(uuid.uuid4()))
    model_type: ModelType = ModelType.RISK_ENSEMBLE
    version: str = "1.0.0"
    stage: ModelStage = ModelStage.DEVELOPMENT
    created_at: datetime = field(default_factory=lambda: datetime.now(timezone.utc))
    created_by: str = ""
    description: str = ""
    training_run: TrainingRun | None = None
    metrics: dict[str, float] = field(default_factory=dict)
    artifact_path: str = ""
    artifact_hash: str = ""
    tags: dict[str, str] = field(default_factory=dict)
    parent_version_id: str | None = None
    config: dict[str, Any] = field(default_factory=dict)

    @property
    def full_name(self) -> str:
        return f"{self.model_type.value}:{self.version}"


class ModelRegistry:
    """Central registry for model version management."""

    def __init__(self):
        self._versions: dict[str, ModelVersion] = {}
        self._production: dict[ModelType, str] = {}

    def register_model(
        self,
        model_type: ModelType,
        version: str,
        metrics: dict[str, float],
        artifact_path: str = "",
        description: str = "",
        training_run: TrainingRun | None = None,
        tags: dict[str, str] | None = None,
    ) -> ModelVersion:
        mv = ModelVersion(
            model_type=model_type,
            version=version,
            metrics=metrics,
            artifact_path=artifact_path,
            description=description,
            training_run=training_run,
            tags=tags or {},
        )

        if artifact_path:
            path = Path(artifact_path)
            if path.exists():
                mv.artifact_hash = hashlib.sha256(path.read_bytes()).hexdigest()

        self._versions[mv.version_id] = mv
        return mv

    def promote_to_staging(self, version_id: str) -> ModelVersion:
        mv = self._versions[version_id]
        mv.stage = ModelStage.STAGING
        return mv

    def promote_to_production(self, version_id: str) -> ModelVersion:
        mv = self._versions[version_id]

        # Archive current production
        current_prod = self._production.get(mv.model_type)
        if current_prod and current_prod in self._versions:
            self._versions[current_prod].stage = ModelStage.ARCHIVED

        mv.stage = ModelStage.PRODUCTION
        self._production[mv.model_type] = version_id
        return mv

    def get_production_model(self, model_type: ModelType) -> ModelVersion | None:
        vid = self._production.get(model_type)
        return self._versions.get(vid) if vid else None

    def list_versions(
        self,
        model_type: ModelType | None = None,
        stage: ModelStage | None = None,
    ) -> list[ModelVersion]:
        versions = self._versions.values()
        if model_type:
            versions = [v for v in versions if v.model_type == model_type]
        if stage:
            versions = [v for v in versions if v.stage == stage]
        return sorted(versions, key=lambda v: v.created_at, reverse=True)

    def compare_versions(
        self,
        version_id_a: str,
        version_id_b: str,
    ) -> dict:
        a = self._versions[version_id_a]
        b = self._versions[version_id_b]

        metric_comparison = {}
        all_metrics = set(a.metrics) | set(b.metrics)
        for m in all_metrics:
            va = a.metrics.get(m)
            vb = b.metrics.get(m)
            metric_comparison[m] = {
                "version_a": va,
                "version_b": vb,
                "delta": (vb - va) if va is not None and vb is not None else None,
            }

        return {
            "version_a": {"id": a.version_id, "version": a.version, "stage": a.stage.value},
            "version_b": {"id": b.version_id, "version": b.version, "stage": b.stage.value},
            "metrics": metric_comparison,
        }

    def get_lineage(self, version_id: str) -> list[ModelVersion]:
        """Get the version lineage (ancestry) of a model."""
        lineage = []
        current = self._versions.get(version_id)
        while current:
            lineage.append(current)
            if current.parent_version_id:
                current = self._versions.get(current.parent_version_id)
            else:
                break
        return lineage
