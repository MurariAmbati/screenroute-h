# made by murari ambati
"""Plugin and extension system for ScreenRoute."""

from __future__ import annotations

import importlib
import logging
from dataclasses import dataclass, field
from enum import Enum
from typing import Any, Callable, Protocol

logger = logging.getLogger(__name__)


class PluginType(str, Enum):
    RISK_MODEL = "risk_model"
    GUIDELINE = "guideline"
    DATA_SOURCE = "data_source"
    VISUALIZATION = "visualization"
    EXPORT_FORMAT = "export_format"
    NOTIFICATION_CHANNEL = "notification_channel"
    AUTH_PROVIDER = "auth_provider"
    SIMULATION_ENGINE = "simulation_engine"


class PluginStatus(str, Enum):
    DISCOVERED = "discovered"
    LOADED = "loaded"
    ACTIVATED = "activated"
    DEACTIVATED = "deactivated"
    ERROR = "error"


class HookPoint(str, Enum):
    PRE_RISK_CALCULATION = "pre_risk_calculation"
    POST_RISK_CALCULATION = "post_risk_calculation"
    PRE_SCREENING_DECISION = "pre_screening_decision"
    POST_SCREENING_DECISION = "post_screening_decision"
    PATIENT_CREATED = "patient_created"
    PATIENT_UPDATED = "patient_updated"
    SCREENING_COMPLETED = "screening_completed"
    REPORT_GENERATED = "report_generated"
    SIMULATION_STARTED = "simulation_started"
    SIMULATION_COMPLETED = "simulation_completed"
    CONSENT_CHANGED = "consent_changed"
    GUIDELINE_UPDATED = "guideline_updated"


class PluginInterface(Protocol):
    """Protocol that all plugins must implement."""

    @property
    def name(self) -> str: ...

    @property
    def version(self) -> str: ...

    @property
    def plugin_type(self) -> PluginType: ...

    def initialize(self, config: dict[str, Any]) -> None: ...

    def shutdown(self) -> None: ...


@dataclass
class PluginManifest:
    name: str
    version: str
    plugin_type: PluginType
    author: str
    description: str
    entry_point: str
    dependencies: list[str] = field(default_factory=list)
    config_schema: dict[str, Any] = field(default_factory=dict)
    hooks: list[HookPoint] = field(default_factory=list)
    permissions: list[str] = field(default_factory=list)


@dataclass
class PluginInstance:
    manifest: PluginManifest
    status: PluginStatus = PluginStatus.DISCOVERED
    instance: Any = None
    error: str | None = None
    config: dict[str, Any] = field(default_factory=dict)


class HookRegistry:
    """Manages hook subscriptions and execution."""

    def __init__(self):
        self._hooks: dict[HookPoint, list[tuple[str, Callable]]] = {
            hook: [] for hook in HookPoint
        }

    def register(self, hook: HookPoint, plugin_name: str, callback: Callable) -> None:
        self._hooks[hook].append((plugin_name, callback))
        logger.info(f"Plugin '{plugin_name}' registered for hook '{hook.value}'")

    def unregister(self, plugin_name: str) -> None:
        for hook in HookPoint:
            self._hooks[hook] = [
                (name, cb) for name, cb in self._hooks[hook] if name != plugin_name
            ]

    def execute(self, hook: HookPoint, context: dict[str, Any]) -> dict[str, Any]:
        result = context.copy()
        for plugin_name, callback in self._hooks[hook]:
            try:
                hook_result = callback(result)
                if isinstance(hook_result, dict):
                    result.update(hook_result)
            except Exception as e:
                logger.error(f"Hook error in plugin '{plugin_name}' for '{hook.value}': {e}")
        return result


class PluginRegistry:
    """Central plugin registry and lifecycle manager."""

    def __init__(self):
        self.plugins: dict[str, PluginInstance] = {}
        self.hooks = HookRegistry()
        self._type_index: dict[PluginType, list[str]] = {pt: [] for pt in PluginType}

    def discover(self, manifest: PluginManifest) -> None:
        if manifest.name in self.plugins:
            logger.warning(f"Plugin '{manifest.name}' already registered")
            return

        instance = PluginInstance(manifest=manifest)
        self.plugins[manifest.name] = instance
        self._type_index[manifest.plugin_type].append(manifest.name)
        logger.info(f"Discovered plugin: {manifest.name} v{manifest.version}")

    def load(self, plugin_name: str, config: dict[str, Any] | None = None) -> bool:
        plugin = self.plugins.get(plugin_name)
        if not plugin:
            logger.error(f"Plugin '{plugin_name}' not found")
            return False

        for dep in plugin.manifest.dependencies:
            dep_plugin = self.plugins.get(dep)
            if not dep_plugin or dep_plugin.status not in (
                PluginStatus.LOADED,
                PluginStatus.ACTIVATED,
            ):
                logger.error(f"Dependency '{dep}' not satisfied for '{plugin_name}'")
                plugin.status = PluginStatus.ERROR
                plugin.error = f"Missing dependency: {dep}"
                return False

        try:
            module_path, class_name = plugin.manifest.entry_point.rsplit(".", 1)
            module = importlib.import_module(module_path)
            plugin_class = getattr(module, class_name)
            plugin.instance = plugin_class()
            plugin.config = config or {}
            plugin.instance.initialize(plugin.config)
            plugin.status = PluginStatus.LOADED

            for hook in plugin.manifest.hooks:
                hook_method = getattr(plugin.instance, f"on_{hook.value}", None)
                if hook_method:
                    self.hooks.register(hook, plugin_name, hook_method)

            logger.info(f"Loaded plugin: {plugin_name}")
            return True

        except Exception as e:
            plugin.status = PluginStatus.ERROR
            plugin.error = str(e)
            logger.error(f"Failed to load plugin '{plugin_name}': {e}")
            return False

    def activate(self, plugin_name: str) -> bool:
        plugin = self.plugins.get(plugin_name)
        if not plugin or plugin.status != PluginStatus.LOADED:
            return False
        plugin.status = PluginStatus.ACTIVATED
        logger.info(f"Activated plugin: {plugin_name}")
        return True

    def deactivate(self, plugin_name: str) -> bool:
        plugin = self.plugins.get(plugin_name)
        if not plugin or plugin.status != PluginStatus.ACTIVATED:
            return False
        plugin.status = PluginStatus.DEACTIVATED
        self.hooks.unregister(plugin_name)
        if plugin.instance:
            try:
                plugin.instance.shutdown()
            except Exception as e:
                logger.error(f"Error shutting down plugin '{plugin_name}': {e}")
        logger.info(f"Deactivated plugin: {plugin_name}")
        return True

    def get_plugins_by_type(self, plugin_type: PluginType) -> list[PluginInstance]:
        names = self._type_index.get(plugin_type, [])
        return [self.plugins[n] for n in names if n in self.plugins]

    def get_active_plugins(self) -> list[PluginInstance]:
        return [p for p in self.plugins.values() if p.status == PluginStatus.ACTIVATED]

    def list_all(self) -> list[dict[str, Any]]:
        return [
            {
                "name": p.manifest.name,
                "version": p.manifest.version,
                "type": p.manifest.plugin_type.value,
                "status": p.status.value,
                "author": p.manifest.author,
                "description": p.manifest.description,
                "error": p.error,
            }
            for p in self.plugins.values()
        ]


# Built-in plugin manifests
BUILTIN_PLUGINS: list[PluginManifest] = [
    PluginManifest(
        name="gail_model",
        version="1.0.0",
        plugin_type=PluginType.RISK_MODEL,
        author="ScreenRoute Team",
        description="Gail Model (BCRAT) risk calculator",
        entry_point="ml.risk.gail.GailRiskPlugin",
        hooks=[HookPoint.PRE_RISK_CALCULATION, HookPoint.POST_RISK_CALCULATION],
    ),
    PluginManifest(
        name="tyrer_cuzick",
        version="1.0.0",
        plugin_type=PluginType.RISK_MODEL,
        author="ScreenRoute Team",
        description="Tyrer-Cuzick (IBIS) risk model",
        entry_point="ml.risk.tyrer_cuzick.TyrerCuzickPlugin",
        hooks=[HookPoint.PRE_RISK_CALCULATION, HookPoint.POST_RISK_CALCULATION],
    ),
    PluginManifest(
        name="uspstf_guidelines",
        version="2024.1",
        plugin_type=PluginType.GUIDELINE,
        author="ScreenRoute Team",
        description="USPSTF breast cancer screening guidelines",
        entry_point="clinical.guidelines.uspstf.USPSTFPlugin",
        hooks=[HookPoint.PRE_SCREENING_DECISION, HookPoint.GUIDELINE_UPDATED],
    ),
    PluginManifest(
        name="fhir_export",
        version="1.0.0",
        plugin_type=PluginType.EXPORT_FORMAT,
        author="ScreenRoute Team",
        description="FHIR R4 resource export",
        entry_point="clinical.fhir.export.FHIRExportPlugin",
        hooks=[HookPoint.REPORT_GENERATED],
    ),
]
