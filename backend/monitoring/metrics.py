# made by murari ambati
"""Real-time monitoring system for model performance and data quality."""

from __future__ import annotations

import time
from collections import deque
from dataclasses import dataclass, field
from enum import Enum
from typing import Any

import numpy as np


class AlertSeverity(str, Enum):
    INFO = "info"
    WARNING = "warning"
    CRITICAL = "critical"


class MetricType(str, Enum):
    GAUGE = "gauge"
    COUNTER = "counter"
    HISTOGRAM = "histogram"
    SUMMARY = "summary"


@dataclass
class Alert:
    alert_id: str
    severity: AlertSeverity
    metric_name: str
    message: str
    current_value: float
    threshold: float
    timestamp: float = 0.0

    def __post_init__(self):
        if self.timestamp == 0.0:
            self.timestamp = time.time()


@dataclass
class MetricPoint:
    name: str
    value: float
    timestamp: float
    labels: dict[str, str] = field(default_factory=dict)


class PrometheusMetrics:
    """Prometheus-compatible metrics collector."""

    def __init__(self):
        self.counters: dict[str, float] = {}
        self.gauges: dict[str, float] = {}
        self.histograms: dict[str, list[float]] = {}
        self.history: dict[str, deque[MetricPoint]] = {}
        self.max_history = 10000

    def inc_counter(self, name: str, value: float = 1.0, labels: dict[str, str] | None = None) -> None:
        key = self._key(name, labels)
        self.counters[key] = self.counters.get(key, 0) + value
        self._record(name, self.counters[key], labels)

    def set_gauge(self, name: str, value: float, labels: dict[str, str] | None = None) -> None:
        key = self._key(name, labels)
        self.gauges[key] = value
        self._record(name, value, labels)

    def observe_histogram(self, name: str, value: float, labels: dict[str, str] | None = None) -> None:
        key = self._key(name, labels)
        if key not in self.histograms:
            self.histograms[key] = []
        self.histograms[key].append(value)
        self._record(name, value, labels)

    def get_histogram_stats(self, name: str, labels: dict[str, str] | None = None) -> dict[str, float]:
        key = self._key(name, labels)
        values = self.histograms.get(key, [])
        if not values:
            return {}
        arr = np.array(values)
        return {
            "count": len(values),
            "sum": float(arr.sum()),
            "mean": float(arr.mean()),
            "p50": float(np.percentile(arr, 50)),
            "p95": float(np.percentile(arr, 95)),
            "p99": float(np.percentile(arr, 99)),
        }

    def expose(self) -> str:
        """Expose metrics in Prometheus text format."""
        lines = []
        for key, val in self.counters.items():
            lines.append(f"# TYPE {key} counter")
            lines.append(f"{key} {val}")
        for key, val in self.gauges.items():
            lines.append(f"# TYPE {key} gauge")
            lines.append(f"{key} {val}")
        for key, values in self.histograms.items():
            if values:
                arr = np.array(values)
                lines.append(f"# TYPE {key} histogram")
                lines.append(f'{key}_count {len(values)}')
                lines.append(f'{key}_sum {arr.sum():.6f}')
                for q in [0.5, 0.9, 0.95, 0.99]:
                    lines.append(f'{key}{{quantile="{q}"}} {np.percentile(arr, q * 100):.6f}')
        return "\n".join(lines)

    def _key(self, name: str, labels: dict[str, str] | None) -> str:
        if not labels:
            return name
        label_str = ",".join(f'{k}="{v}"' for k, v in sorted(labels.items()))
        return f"{name}{{{label_str}}}"

    def _record(self, name: str, value: float, labels: dict[str, str] | None) -> None:
        if name not in self.history:
            self.history[name] = deque(maxlen=self.max_history)
        self.history[name].append(MetricPoint(name, value, time.time(), labels or {}))


class ModelDriftDetector:
    """Detect model performance drift using statistical tests."""

    def __init__(
        self,
        window_size: int = 500,
        significance_level: float = 0.05,
    ):
        self.window_size = window_size
        self.significance_level = significance_level
        self.reference_predictions: deque[float] = deque(maxlen=window_size)
        self.current_predictions: deque[float] = deque(maxlen=window_size)
        self.reference_calibration: deque[tuple[float, float]] = deque(maxlen=window_size)
        self.current_calibration: deque[tuple[float, float]] = deque(maxlen=window_size)
        self.alerts: list[Alert] = []

    def update_reference(self, predictions: list[float], actuals: list[float] | None = None) -> None:
        self.reference_predictions.extend(predictions)
        if actuals:
            for p, a in zip(predictions, actuals):
                self.reference_calibration.append((p, a))

    def check_drift(self, predictions: list[float], actuals: list[float] | None = None) -> list[Alert]:
        self.current_predictions.extend(predictions)
        if actuals:
            for p, a in zip(predictions, actuals):
                self.current_calibration.append((p, a))

        alerts: list[Alert] = []

        if len(self.reference_predictions) >= self.window_size // 2 and len(self.current_predictions) >= self.window_size // 2:
            ref = np.array(list(self.reference_predictions))
            cur = np.array(list(self.current_predictions))

            # PSI (Population Stability Index)
            psi = self._compute_psi(ref, cur)
            if psi > 0.2:
                alerts.append(Alert(
                    alert_id=f"psi_drift_{int(time.time())}",
                    severity=AlertSeverity.CRITICAL,
                    metric_name="prediction_stability_index",
                    message=f"PSI = {psi:.4f} > 0.2 threshold. Significant prediction distribution shift.",
                    current_value=psi,
                    threshold=0.2,
                ))
            elif psi > 0.1:
                alerts.append(Alert(
                    alert_id=f"psi_warning_{int(time.time())}",
                    severity=AlertSeverity.WARNING,
                    metric_name="prediction_stability_index",
                    message=f"PSI = {psi:.4f} > 0.1. Moderate prediction distribution shift.",
                    current_value=psi,
                    threshold=0.1,
                ))

            # KS test approximation
            ks_stat = self._ks_statistic(ref, cur)
            ks_threshold = 1.36 * np.sqrt((len(ref) + len(cur)) / (len(ref) * len(cur)))
            if ks_stat > ks_threshold:
                alerts.append(Alert(
                    alert_id=f"ks_drift_{int(time.time())}",
                    severity=AlertSeverity.WARNING,
                    metric_name="ks_statistic",
                    message=f"KS statistic = {ks_stat:.4f} > {ks_threshold:.4f}. Distribution shift detected.",
                    current_value=ks_stat,
                    threshold=ks_threshold,
                ))

        # Calibration drift
        if len(self.current_calibration) >= 100:
            ece = self._compute_ece(list(self.current_calibration))
            if ece > 0.10:
                alerts.append(Alert(
                    alert_id=f"calibration_drift_{int(time.time())}",
                    severity=AlertSeverity.CRITICAL,
                    metric_name="expected_calibration_error",
                    message=f"ECE = {ece:.4f} > 0.10. Model needs recalibration.",
                    current_value=ece,
                    threshold=0.10,
                ))

        self.alerts.extend(alerts)
        return alerts

    def _compute_psi(self, reference: np.ndarray, current: np.ndarray, n_bins: int = 10) -> float:
        bins = np.linspace(
            min(reference.min(), current.min()),
            max(reference.max(), current.max()),
            n_bins + 1,
        )
        ref_hist, _ = np.histogram(reference, bins=bins)
        cur_hist, _ = np.histogram(current, bins=bins)

        ref_pct = (ref_hist + 1) / (len(reference) + n_bins)
        cur_pct = (cur_hist + 1) / (len(current) + n_bins)

        psi = np.sum((cur_pct - ref_pct) * np.log(cur_pct / ref_pct))
        return float(psi)

    def _ks_statistic(self, ref: np.ndarray, cur: np.ndarray) -> float:
        all_values = np.sort(np.concatenate([ref, cur]))
        ref_cdf = np.searchsorted(np.sort(ref), all_values, side="right") / len(ref)
        cur_cdf = np.searchsorted(np.sort(cur), all_values, side="right") / len(cur)
        return float(np.max(np.abs(ref_cdf - cur_cdf)))

    def _compute_ece(self, calibration_data: list[tuple[float, float]], n_bins: int = 10) -> float:
        preds = np.array([p for p, _ in calibration_data])
        actuals = np.array([a for _, a in calibration_data])
        bins = np.linspace(0, 1, n_bins + 1)
        ece = 0.0
        for i in range(n_bins):
            mask = (preds >= bins[i]) & (preds < bins[i + 1])
            if mask.sum() > 0:
                avg_pred = preds[mask].mean()
                avg_actual = actuals[mask].mean()
                ece += (mask.sum() / len(preds)) * abs(avg_pred - avg_actual)
        return float(ece)


class DataQualityMonitor:
    """Real-time data quality monitoring for incoming screening data."""

    def __init__(self):
        self.feature_stats: dict[str, dict[str, float]] = {}
        self.alerts: list[Alert] = []

    def set_reference_stats(self, stats: dict[str, dict[str, float]]) -> None:
        self.feature_stats = stats

    def check_batch(self, batch: dict[str, np.ndarray]) -> list[Alert]:
        alerts: list[Alert] = []

        for feature_name, values in batch.items():
            ref = self.feature_stats.get(feature_name)
            if ref is None:
                continue

            float_vals = values.astype(float)
            valid_vals = float_vals[~np.isnan(float_vals)]

            # Missing rate check
            missing_rate = np.isnan(float_vals).sum() / len(float_vals)
            if missing_rate > 0.2:
                alerts.append(Alert(
                    alert_id=f"missing_{feature_name}_{int(time.time())}",
                    severity=AlertSeverity.WARNING,
                    metric_name=f"missing_rate_{feature_name}",
                    message=f"High missing rate for {feature_name}: {missing_rate:.1%}",
                    current_value=missing_rate,
                    threshold=0.2,
                ))

            if len(valid_vals) == 0:
                continue

            # Range check
            ref_min, ref_max = ref.get("min", -np.inf), ref.get("max", np.inf)
            ref_range = ref_max - ref_min if ref_max != ref_min else 1.0
            out_of_range = ((valid_vals < ref_min - 0.5 * ref_range) | (valid_vals > ref_max + 0.5 * ref_range)).sum()
            if out_of_range / len(valid_vals) > 0.05:
                alerts.append(Alert(
                    alert_id=f"range_{feature_name}_{int(time.time())}",
                    severity=AlertSeverity.WARNING,
                    metric_name=f"out_of_range_{feature_name}",
                    message=f"{out_of_range} values out of expected range for {feature_name}",
                    current_value=float(out_of_range),
                    threshold=len(valid_vals) * 0.05,
                ))

            # Distribution shift
            batch_mean = float(valid_vals.mean())
            ref_mean = ref.get("mean", 0)
            ref_std = ref.get("std", 1) or 1
            z_score = abs(batch_mean - ref_mean) / (ref_std / np.sqrt(len(valid_vals)))
            if z_score > 3.0:
                alerts.append(Alert(
                    alert_id=f"shift_{feature_name}_{int(time.time())}",
                    severity=AlertSeverity.CRITICAL,
                    metric_name=f"distribution_shift_{feature_name}",
                    message=f"Mean shift for {feature_name}: {batch_mean:.4f} vs ref {ref_mean:.4f} (z={z_score:.2f})",
                    current_value=z_score,
                    threshold=3.0,
                ))

        self.alerts.extend(alerts)
        return alerts


class HealthCheckService:
    """System health check aggregator."""

    def __init__(self):
        self.checks: dict[str, dict[str, Any]] = {}

    def register_check(self, name: str, check_fn: Any) -> None:
        self.checks[name] = {"fn": check_fn, "status": "unknown", "last_check": 0}

    def run_all(self) -> dict[str, Any]:
        results: dict[str, Any] = {}
        all_healthy = True

        for name, check in self.checks.items():
            try:
                status = check["fn"]()
                check["status"] = "healthy" if status else "unhealthy"
                check["last_check"] = time.time()
                if not status:
                    all_healthy = False
            except Exception as e:
                check["status"] = "error"
                check["last_check"] = time.time()
                all_healthy = False
                status = str(e)

            results[name] = {
                "status": check["status"],
                "last_check": check["last_check"],
            }

        results["overall"] = "healthy" if all_healthy else "degraded"
        return results
