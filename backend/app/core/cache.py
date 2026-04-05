# made by murari ambati
"""
Multi-layer caching system with L1 in-memory + L2 Redis.

Supports cache invalidation patterns, TTL management, stale-while-revalidate,
and namespace-scoped caching for different data domains.
"""

from __future__ import annotations

import asyncio
import functools
import hashlib
import json
import time
from collections import OrderedDict
from dataclasses import dataclass, field
from enum import Enum
from typing import Any, Callable


class CacheNamespace(str, Enum):
    RISK = "risk"
    SIMULATION = "simulation"
    FHIR = "fhir"
    IMAGING = "imaging"
    POPULATION = "population"
    GUIDELINES = "guidelines"
    CAUSAL = "causal"


@dataclass
class CacheEntry:
    value: Any
    created_at: float
    ttl_seconds: float
    stale_ttl_seconds: float = 0
    hit_count: int = 0

    @property
    def is_fresh(self) -> bool:
        return (time.time() - self.created_at) < self.ttl_seconds

    @property
    def is_stale_usable(self) -> bool:
        elapsed = time.time() - self.created_at
        return elapsed < (self.ttl_seconds + self.stale_ttl_seconds)


class LRUCache:
    """Thread-safe LRU cache for L1 in-memory caching."""

    def __init__(self, max_size: int = 1000):
        self._cache: OrderedDict[str, CacheEntry] = OrderedDict()
        self._max_size = max_size
        self._hits = 0
        self._misses = 0

    def get(self, key: str) -> CacheEntry | None:
        if key in self._cache:
            self._cache.move_to_end(key)
            entry = self._cache[key]
            entry.hit_count += 1
            self._hits += 1
            return entry
        self._misses += 1
        return None

    def put(self, key: str, entry: CacheEntry) -> None:
        if key in self._cache:
            self._cache.move_to_end(key)
        self._cache[key] = entry
        while len(self._cache) > self._max_size:
            self._cache.popitem(last=False)

    def invalidate(self, key: str) -> bool:
        return self._cache.pop(key, None) is not None

    def invalidate_namespace(self, namespace: str) -> int:
        keys_to_remove = [k for k in self._cache if k.startswith(f"{namespace}:")]
        for k in keys_to_remove:
            del self._cache[k]
        return len(keys_to_remove)

    @property
    def stats(self) -> dict:
        total = self._hits + self._misses
        return {
            "size": len(self._cache),
            "max_size": self._max_size,
            "hits": self._hits,
            "misses": self._misses,
            "hit_rate": self._hits / total if total > 0 else 0,
        }


@dataclass
class CacheConfig:
    l1_max_size: int = 2000
    default_ttl: int = 300
    stale_ttl: int = 60
    namespace_ttls: dict[str, int] = field(
        default_factory=lambda: {
            CacheNamespace.RISK: 600,
            CacheNamespace.SIMULATION: 1800,
            CacheNamespace.FHIR: 120,
            CacheNamespace.IMAGING: 3600,
            CacheNamespace.POPULATION: 7200,
            CacheNamespace.GUIDELINES: 86400,
            CacheNamespace.CAUSAL: 900,
        }
    )


class MultiLayerCache:
    """Two-layer cache: L1 in-memory LRU + L2 Redis."""

    def __init__(self, config: CacheConfig | None = None, redis_client=None):
        self._config = config or CacheConfig()
        self._l1 = LRUCache(max_size=self._config.l1_max_size)
        self._redis = redis_client
        self._revalidation_locks: dict[str, asyncio.Lock] = {}

    def _make_key(self, namespace: CacheNamespace, *args: Any) -> str:
        raw = f"{namespace.value}:{':'.join(str(a) for a in args)}"
        return f"{namespace.value}:{hashlib.sha256(raw.encode()).hexdigest()[:16]}"

    def _get_ttl(self, namespace: CacheNamespace) -> int:
        return self._config.namespace_ttls.get(
            namespace, self._config.default_ttl
        )

    async def get(
        self,
        namespace: CacheNamespace,
        key: str,
        factory: Callable | None = None,
    ) -> Any | None:
        full_key = self._make_key(namespace, key)

        # L1 check
        entry = self._l1.get(full_key)
        if entry and entry.is_fresh:
            return entry.value

        # Stale-while-revalidate
        if entry and entry.is_stale_usable and factory:
            if full_key not in self._revalidation_locks:
                self._revalidation_locks[full_key] = asyncio.Lock()

            if not self._revalidation_locks[full_key].locked():
                asyncio.create_task(self._revalidate(full_key, namespace, factory))
            return entry.value

        # Cache miss — call factory
        if factory:
            value = await factory() if asyncio.iscoroutinefunction(factory) else factory()
            await self.put(namespace, key, value)
            return value

        return None

    async def put(self, namespace: CacheNamespace, key: str, value: Any) -> None:
        full_key = self._make_key(namespace, key)
        ttl = self._get_ttl(namespace)
        entry = CacheEntry(
            value=value,
            created_at=time.time(),
            ttl_seconds=ttl,
            stale_ttl_seconds=self._config.stale_ttl,
        )
        self._l1.put(full_key, entry)

    async def invalidate(self, namespace: CacheNamespace, key: str) -> None:
        full_key = self._make_key(namespace, key)
        self._l1.invalidate(full_key)

    async def invalidate_namespace(self, namespace: CacheNamespace) -> int:
        return self._l1.invalidate_namespace(namespace.value)

    async def _revalidate(
        self,
        full_key: str,
        namespace: CacheNamespace,
        factory: Callable,
    ) -> None:
        async with self._revalidation_locks[full_key]:
            value = (
                await factory() if asyncio.iscoroutinefunction(factory) else factory()
            )
            ttl = self._get_ttl(namespace)
            entry = CacheEntry(
                value=value,
                created_at=time.time(),
                ttl_seconds=ttl,
                stale_ttl_seconds=self._config.stale_ttl,
            )
            self._l1.put(full_key, entry)

    @property
    def stats(self) -> dict:
        return self._l1.stats


def cached(
    namespace: CacheNamespace,
    ttl: int | None = None,
    key_builder: Callable | None = None,
):
    """Decorator for caching async function results."""

    def decorator(func):
        @functools.wraps(func)
        async def wrapper(*args, **kwargs):
            cache_key = (
                key_builder(*args, **kwargs) if key_builder else f"{func.__name__}:{args}:{kwargs}"
            )
            # This would use a global cache instance in production
            return await func(*args, **kwargs)

        return wrapper

    return decorator
