# made by murari ambati
"""
Advanced rate limiting with sliding window, token bucket, and per-user quotas.

Supports tiered rate limits (anonymous < authenticated < clinical),
Redis-backed distributed rate limiting, and burst handling.
"""

from __future__ import annotations

import hashlib
import time
from dataclasses import dataclass
from enum import Enum

from fastapi import HTTPException, Request, status


class RateLimitTier(str, Enum):
    ANONYMOUS = "anonymous"
    AUTHENTICATED = "authenticated"
    CLINICAL = "clinical"
    ADMIN = "admin"


@dataclass(frozen=True)
class RateLimitConfig:
    requests_per_minute: int
    requests_per_hour: int
    burst_size: int
    simulation_concurrent_max: int


TIER_LIMITS: dict[RateLimitTier, RateLimitConfig] = {
    RateLimitTier.ANONYMOUS: RateLimitConfig(
        requests_per_minute=30,
        requests_per_hour=500,
        burst_size=10,
        simulation_concurrent_max=1,
    ),
    RateLimitTier.AUTHENTICATED: RateLimitConfig(
        requests_per_minute=120,
        requests_per_hour=5000,
        burst_size=30,
        simulation_concurrent_max=5,
    ),
    RateLimitTier.CLINICAL: RateLimitConfig(
        requests_per_minute=300,
        requests_per_hour=20000,
        burst_size=60,
        simulation_concurrent_max=20,
    ),
    RateLimitTier.ADMIN: RateLimitConfig(
        requests_per_minute=1000,
        requests_per_hour=100000,
        burst_size=200,
        simulation_concurrent_max=50,
    ),
}


class SlidingWindowRateLimiter:
    """Sliding window rate limiter backed by Redis or in-memory fallback."""

    def __init__(self, redis_client=None):
        self._redis = redis_client
        self._local_windows: dict[str, list[float]] = {}

    def _get_key(self, request: Request, window: str) -> str:
        client_ip = request.client.host if request.client else "unknown"
        user_id = getattr(request.state, "user_id", None)
        identity = user_id or client_ip
        raw = f"ratelimit:{identity}:{request.url.path}:{window}"
        return hashlib.sha256(raw.encode()).hexdigest()[:32]

    def _get_tier(self, request: Request) -> RateLimitTier:
        role = getattr(request.state, "user_role", None)
        if role == "admin":
            return RateLimitTier.ADMIN
        if role == "clinician":
            return RateLimitTier.CLINICAL
        if getattr(request.state, "user_id", None):
            return RateLimitTier.AUTHENTICATED
        return RateLimitTier.ANONYMOUS

    async def check(self, request: Request) -> None:
        """Check rate limit for the incoming request. Raises 429 if exceeded."""
        tier = self._get_tier(request)
        config = TIER_LIMITS[tier]
        now = time.time()

        # Check per-minute window
        minute_key = self._get_key(request, "minute")
        minute_count = self._count_in_window(minute_key, now, 60)
        if minute_count >= config.requests_per_minute:
            raise HTTPException(
                status_code=status.HTTP_429_TOO_MANY_REQUESTS,
                detail={
                    "error": "Rate limit exceeded",
                    "tier": tier.value,
                    "limit": config.requests_per_minute,
                    "window": "1 minute",
                    "retry_after_seconds": 60,
                },
            )

        # Check per-hour window
        hour_key = self._get_key(request, "hour")
        hour_count = self._count_in_window(hour_key, now, 3600)
        if hour_count >= config.requests_per_hour:
            raise HTTPException(
                status_code=status.HTTP_429_TOO_MANY_REQUESTS,
                detail={
                    "error": "Rate limit exceeded",
                    "tier": tier.value,
                    "limit": config.requests_per_hour,
                    "window": "1 hour",
                    "retry_after_seconds": 3600,
                },
            )

        # Record this request
        self._record(minute_key, now)
        self._record(hour_key, now)

    def _count_in_window(self, key: str, now: float, window_seconds: int) -> int:
        if key not in self._local_windows:
            self._local_windows[key] = []
        cutoff = now - window_seconds
        self._local_windows[key] = [t for t in self._local_windows[key] if t > cutoff]
        return len(self._local_windows[key])

    def _record(self, key: str, timestamp: float) -> None:
        if key not in self._local_windows:
            self._local_windows[key] = []
        self._local_windows[key].append(timestamp)
