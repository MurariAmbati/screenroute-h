# made by murari ambati
"""
ScreenRoute — Federated Data Mesh
==================================

Data-mesh architecture for federated governance across institutions with
domain-oriented data products, self-serve platform abstractions,
federated computational governance, and data product discovery / lineage.

Designed for multi-institutional breast cancer screening research networks
where each site retains sovereignty over its data while enabling
cross-institutional cohort analytics, model training, and policy simulation.
"""

from __future__ import annotations

import hashlib
import json
import time
import uuid
from dataclasses import dataclass, field
from enum import Enum
from typing import Any, Dict, List, Optional, Tuple


# ---------------------------------------------------------------------------
# Data Product Specification
# ---------------------------------------------------------------------------

class DataProductType(Enum):
    SOURCE_ALIGNED = "source_aligned"
    AGGREGATE = "aggregate"
    CONSUMER_ALIGNED = "consumer_aligned"
    FEATURE_STORE = "feature_store"
    MODEL_ARTIFACT = "model_artifact"


class PrivacyLevel(Enum):
    PUBLIC = "public"
    DE_IDENTIFIED = "de_identified"
    LIMITED = "limited"
    RESTRICTED = "restricted"
    CONFIDENTIAL = "confidential"


class DataQualityDimension(Enum):
    COMPLETENESS = "completeness"
    ACCURACY = "accuracy"
    TIMELINESS = "timeliness"
    CONSISTENCY = "consistency"
    UNIQUENESS = "uniqueness"
    VALIDITY = "validity"


@dataclass
class SchemaField:
    name: str
    dtype: str  # "int64", "float32", "string", "datetime", "binary"
    nullable: bool = True
    description: str = ""
    pii: bool = False
    sensitivity: PrivacyLevel = PrivacyLevel.PUBLIC


@dataclass
class DataProductSchema:
    fields: List[SchemaField]
    version: str = "1.0.0"
    primary_key: List[str] = field(default_factory=list)
    partitions: List[str] = field(default_factory=list)

    @property
    def pii_fields(self) -> List[str]:
        return [f.name for f in self.fields if f.pii]

    def fingerprint(self) -> str:
        payload = json.dumps(
            [(f.name, f.dtype, f.nullable) for f in self.fields],
            sort_keys=True,
        ).encode()
        return hashlib.sha256(payload).hexdigest()[:16]


@dataclass
class DataQualityContract:
    dimension: DataQualityDimension
    column: Optional[str]
    threshold: float
    description: str = ""


@dataclass
class SLA:
    freshness_hours: float = 24.0
    availability_percent: float = 99.5
    max_latency_ms: float = 500.0
    max_error_rate: float = 0.01


@dataclass
class DataProduct:
    product_id: str
    name: str
    domain: str  # e.g. "screening", "radiology", "genomics"
    owner: str
    product_type: DataProductType
    schema: DataProductSchema
    privacy_level: PrivacyLevel
    quality_contracts: List[DataQualityContract] = field(default_factory=list)
    sla: SLA = field(default_factory=SLA)
    tags: List[str] = field(default_factory=list)
    description: str = ""
    created_at: float = field(default_factory=time.time)
    version: str = "1.0.0"

    def to_catalog_entry(self) -> Dict[str, Any]:
        return {
            "product_id": self.product_id,
            "name": self.name,
            "domain": self.domain,
            "owner": self.owner,
            "type": self.product_type.value,
            "privacy": self.privacy_level.value,
            "schema_fingerprint": self.schema.fingerprint(),
            "field_count": len(self.schema.fields),
            "pii_fields": self.schema.pii_fields,
            "quality_contracts": len(self.quality_contracts),
            "sla_freshness_h": self.sla.freshness_hours,
            "tags": self.tags,
            "version": self.version,
        }


# ---------------------------------------------------------------------------
# Domain Node — Represents a federated institution / data domain
# ---------------------------------------------------------------------------

@dataclass
class DomainNode:
    node_id: str
    institution: str
    domain: str
    products: Dict[str, DataProduct] = field(default_factory=dict)
    compute_budget_vcpus: int = 8
    storage_budget_gb: int = 100
    trusted_nodes: List[str] = field(default_factory=list)

    def register_product(self, product: DataProduct) -> None:
        self.products[product.product_id] = product

    def list_products(self, privacy_max: PrivacyLevel = PrivacyLevel.CONFIDENTIAL) -> List[DataProduct]:
        level_order = list(PrivacyLevel)
        max_idx = level_order.index(privacy_max)
        return [
            p for p in self.products.values()
            if level_order.index(p.privacy_level) <= max_idx
        ]


# ---------------------------------------------------------------------------
# Governance Policy Engine
# ---------------------------------------------------------------------------

class GovernancePolicyType(Enum):
    ACCESS_CONTROL = "access_control"
    DATA_RETENTION = "data_retention"
    PRIVACY_TRANSFORM = "privacy_transform"
    AUDIT_LOGGING = "audit_logging"
    CONSENT_CHECK = "consent_check"


@dataclass
class GovernancePolicy:
    policy_id: str
    policy_type: GovernancePolicyType
    name: str
    applies_to: List[str]  # product_ids or domain names
    rules: Dict[str, Any] = field(default_factory=dict)
    enabled: bool = True


class GovernanceEngine:
    """Federated computational governance — enforces policies at query time."""

    def __init__(self) -> None:
        self._policies: Dict[str, GovernancePolicy] = {}

    def add_policy(self, policy: GovernancePolicy) -> None:
        self._policies[policy.policy_id] = policy

    def evaluate(
        self,
        product: DataProduct,
        requester: str,
        operation: str,
    ) -> Tuple[bool, List[str]]:
        violations: List[str] = []
        matched = [
            p for p in self._policies.values()
            if p.enabled and (
                product.product_id in p.applies_to
                or product.domain in p.applies_to
            )
        ]
        for policy in matched:
            if policy.policy_type == GovernancePolicyType.ACCESS_CONTROL:
                allowed_roles = policy.rules.get("allowed_roles", [])
                if requester not in allowed_roles and "*" not in allowed_roles:
                    violations.append(
                        f"Policy {policy.name}: requester '{requester}' not in allowed roles"
                    )
            elif policy.policy_type == GovernancePolicyType.CONSENT_CHECK:
                requires_consent = policy.rules.get("requires_consent", False)
                if requires_consent:
                    # In production would query a consent ledger
                    violations.append(
                        f"Policy {policy.name}: consent verification required"
                    )
            elif policy.policy_type == GovernancePolicyType.PRIVACY_TRANSFORM:
                min_k = policy.rules.get("min_k_anonymity", 5)
                if product.privacy_level == PrivacyLevel.RESTRICTED:
                    violations.append(
                        f"Policy {policy.name}: k-anonymity (k={min_k}) transform must be applied"
                    )

        return (len(violations) == 0, violations)


# ---------------------------------------------------------------------------
# Lineage Tracker — DAG of data transformations
# ---------------------------------------------------------------------------

@dataclass
class LineageEdge:
    source_id: str
    target_id: str
    transformation: str  # "join", "aggregate", "filter", "enrich", "model_train"
    timestamp: float = field(default_factory=time.time)
    metadata: Dict[str, Any] = field(default_factory=dict)


class LineageTracker:
    """Tracks data lineage across the mesh as a directed acyclic graph."""

    def __init__(self) -> None:
        self._edges: List[LineageEdge] = []

    def record(
        self,
        source_id: str,
        target_id: str,
        transformation: str,
        metadata: Optional[Dict[str, Any]] = None,
    ) -> LineageEdge:
        edge = LineageEdge(
            source_id=source_id,
            target_id=target_id,
            transformation=transformation,
            metadata=metadata or {},
        )
        self._edges.append(edge)
        return edge

    def upstream(self, product_id: str) -> List[LineageEdge]:
        visited = set()
        result: List[LineageEdge] = []
        queue = [product_id]
        while queue:
            pid = queue.pop(0)
            if pid in visited:
                continue
            visited.add(pid)
            for edge in self._edges:
                if edge.target_id == pid:
                    result.append(edge)
                    queue.append(edge.source_id)
        return result

    def downstream(self, product_id: str) -> List[LineageEdge]:
        visited = set()
        result: List[LineageEdge] = []
        queue = [product_id]
        while queue:
            pid = queue.pop(0)
            if pid in visited:
                continue
            visited.add(pid)
            for edge in self._edges:
                if edge.source_id == pid:
                    result.append(edge)
                    queue.append(edge.target_id)
        return result


# ---------------------------------------------------------------------------
# Data Product Catalog — Global discovery service
# ---------------------------------------------------------------------------

class DataProductCatalog:
    """Central catalog for discovering data products across all domains."""

    def __init__(self) -> None:
        self._nodes: Dict[str, DomainNode] = {}
        self._lineage = LineageTracker()

    def register_node(self, node: DomainNode) -> None:
        self._nodes[node.node_id] = node

    def search(
        self,
        query: Optional[str] = None,
        domain: Optional[str] = None,
        tags: Optional[List[str]] = None,
        privacy_max: PrivacyLevel = PrivacyLevel.DE_IDENTIFIED,
    ) -> List[Dict[str, Any]]:
        results = []
        for node in self._nodes.values():
            for product in node.list_products(privacy_max):
                if domain and product.domain != domain:
                    continue
                if tags and not set(tags).intersection(product.tags):
                    continue
                if query:
                    searchable = f"{product.name} {product.description} {' '.join(product.tags)}"
                    if query.lower() not in searchable.lower():
                        continue
                entry = product.to_catalog_entry()
                entry["institution"] = node.institution
                entry["node_id"] = node.node_id
                results.append(entry)
        return results

    @property
    def lineage(self) -> LineageTracker:
        return self._lineage


# ---------------------------------------------------------------------------
# Federated Query Planner
# ---------------------------------------------------------------------------

@dataclass
class QueryPlan:
    plan_id: str
    steps: List[Dict[str, Any]]
    estimated_cost: float  # compute units
    privacy_transforms: List[str]
    governance_checks: List[str]


class FederatedQueryPlanner:
    """
    Plans cross-domain queries by decomposing them into local sub-queries,
    selecting the optimal execution sites, and inserting privacy-preserving
    transformations where required by governance policies.
    """

    def __init__(
        self,
        catalog: DataProductCatalog,
        governance: GovernanceEngine,
    ) -> None:
        self._catalog = catalog
        self._governance = governance

    def plan(
        self,
        product_ids: List[str],
        requester: str,
        operation: str = "read",
    ) -> QueryPlan:
        steps = []
        privacy_transforms = []
        governance_checks = []

        for pid in product_ids:
            product = self._resolve_product(pid)
            if product is None:
                steps.append({"product_id": pid, "status": "not_found"})
                continue

            allowed, violations = self._governance.evaluate(product, requester, operation)
            governance_checks.extend(violations)

            if product.privacy_level in (PrivacyLevel.RESTRICTED, PrivacyLevel.CONFIDENTIAL):
                privacy_transforms.append(f"k-anonymize({pid})")
                privacy_transforms.append(f"differential-privacy({pid}, eps=1.0)")

            node = self._find_node(pid)
            steps.append({
                "product_id": pid,
                "node_id": node.node_id if node else "unknown",
                "operation": operation,
                "local_query": True,
                "requires_privacy_transform": product.privacy_level.value,
                "governance_passed": allowed,
            })

        # Cross-domain join step
        if len(product_ids) > 1:
            steps.append({
                "operation": "secure_aggregate",
                "inputs": product_ids,
                "method": "secure_multi_party_computation",
            })

        return QueryPlan(
            plan_id=str(uuid.uuid4())[:8],
            steps=steps,
            estimated_cost=len(product_ids) * 1.5,
            privacy_transforms=privacy_transforms,
            governance_checks=governance_checks,
        )

    def _resolve_product(self, product_id: str) -> Optional[DataProduct]:
        for node in self._catalog._nodes.values():
            if product_id in node.products:
                return node.products[product_id]
        return None

    def _find_node(self, product_id: str) -> Optional[DomainNode]:
        for node in self._catalog._nodes.values():
            if product_id in node.products:
                return node
        return None


# ---------------------------------------------------------------------------
# Data Quality Monitor
# ---------------------------------------------------------------------------

class DataQualityMonitor:
    """Continuously monitors data products against their quality contracts."""

    def __init__(self) -> None:
        self._reports: List[Dict[str, Any]] = []

    def check(self, product: DataProduct, sample_stats: Dict[str, float]) -> Dict[str, Any]:
        results = []
        for contract in product.quality_contracts:
            dim = contract.dimension.value
            actual = sample_stats.get(dim, 0.0)
            passed = actual >= contract.threshold
            results.append({
                "dimension": dim,
                "column": contract.column,
                "threshold": contract.threshold,
                "actual": actual,
                "passed": passed,
            })

        report = {
            "product_id": product.product_id,
            "timestamp": time.time(),
            "results": results,
            "overall_pass": all(r["passed"] for r in results),
        }
        self._reports.append(report)
        return report


# ---------------------------------------------------------------------------
# Mesh Orchestrator — Top-level coordinator
# ---------------------------------------------------------------------------

class FederatedDataMesh:
    """
    Top-level orchestrator for the federated data mesh.

    Coordinates domain nodes, data product registration, governance policy
    enforcement, lineage tracking, quality monitoring, and federated query
    planning across a multi-institutional breast cancer screening network.
    """

    def __init__(self) -> None:
        self.catalog = DataProductCatalog()
        self.governance = GovernanceEngine()
        self.planner = FederatedQueryPlanner(self.catalog, self.governance)
        self.quality_monitor = DataQualityMonitor()

    # -- Node management ---
    def add_institution(
        self,
        institution: str,
        domain: str,
        compute_vcpus: int = 8,
        storage_gb: int = 100,
    ) -> DomainNode:
        node = DomainNode(
            node_id=str(uuid.uuid4())[:8],
            institution=institution,
            domain=domain,
            compute_budget_vcpus=compute_vcpus,
            storage_budget_gb=storage_gb,
        )
        self.catalog.register_node(node)
        return node

    # -- Product lifecycle ---
    def publish_product(
        self,
        node: DomainNode,
        name: str,
        schema: DataProductSchema,
        product_type: DataProductType = DataProductType.SOURCE_ALIGNED,
        privacy_level: PrivacyLevel = PrivacyLevel.DE_IDENTIFIED,
        tags: Optional[List[str]] = None,
        quality_contracts: Optional[List[DataQualityContract]] = None,
    ) -> DataProduct:
        product = DataProduct(
            product_id=str(uuid.uuid4())[:8],
            name=name,
            domain=node.domain,
            owner=node.institution,
            product_type=product_type,
            schema=schema,
            privacy_level=privacy_level,
            tags=tags or [],
            quality_contracts=quality_contracts or [],
        )
        node.register_product(product)
        return product

    # -- Federated query ---
    def query(
        self,
        product_ids: List[str],
        requester: str,
    ) -> QueryPlan:
        return self.planner.plan(product_ids, requester)

    # -- Lineage ---
    def record_lineage(
        self,
        source_id: str,
        target_id: str,
        transformation: str,
    ) -> LineageEdge:
        return self.catalog.lineage.record(source_id, target_id, transformation)

    # -- Discovery ---
    def discover(
        self,
        query: Optional[str] = None,
        domain: Optional[str] = None,
        tags: Optional[List[str]] = None,
    ) -> List[Dict[str, Any]]:
        return self.catalog.search(query=query, domain=domain, tags=tags)
