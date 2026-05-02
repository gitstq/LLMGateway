"""
Sliding window rate limiter for LLMGateway.

Supports per-IP and per-API-key rate limiting with configurable
requests-per-minute and requests-per-hour limits.
"""

import logging
import threading
import time
from collections import defaultdict
from typing import Dict, List, Optional

logger = logging.getLogger(__name__)


class SlidingWindow:
    """A simple sliding window counter for rate limiting."""

    def __init__(self, window_seconds: int):
        """Initialize sliding window.

        Args:
            window_seconds: The time window in seconds.
        """
        self._window = window_seconds
        self._timestamps: List[float] = []
        self._lock = threading.Lock()

    def record(self) -> int:
        """Record a request and return the current count.

        Returns:
            The number of requests in the current window.
        """
        now = time.time()
        cutoff = now - self._window

        with self._lock:
            # Remove expired timestamps
            self._timestamps = [t for t in self._timestamps if t > cutoff]
            self._timestamps.append(now)
            return len(self._timestamps)

    @property
    def count(self) -> int:
        """Return the current request count without recording."""
        now = time.time()
        cutoff = now - self._window

        with self._lock:
            self._timestamps = [t for t in self._timestamps if t > cutoff]
            return len(self._timestamps)

    def reset(self) -> None:
        """Clear all recorded timestamps."""
        with self._lock:
            self._timestamps.clear()


class RateLimiter:
    """Rate limiter using sliding windows.

    Supports per-key (IP or API key) rate limiting with configurable
    limits for per-minute and per-hour windows.
    """

    def __init__(self, enabled: bool = True,
                 requests_per_minute: int = 60,
                 requests_per_hour: int = 1000):
        """Initialize rate limiter.

        Args:
            enabled: Whether rate limiting is active.
            requests_per_minute: Max requests per minute per key.
            requests_per_hour: Max requests per hour per key.
        """
        self.enabled = enabled
        self.requests_per_minute = requests_per_minute
        self.requests_per_hour = requests_per_hour

        # Per-key sliding windows: key -> SlidingWindow
        self._minute_windows: Dict[str, SlidingWindow] = defaultdict(
            lambda: SlidingWindow(60)
        )
        self._hour_windows: Dict[str, SlidingWindow] = defaultdict(
            lambda: SlidingWindow(3600)
        )
        self._lock = threading.Lock()

    def check(self, key: str = "global") -> tuple:
        """Check if a request is allowed under rate limits.

        Args:
            key: Identifier for rate limiting (IP address or API key).

        Returns:
            Tuple of (allowed: bool, remaining_minute: int, remaining_hour: int).
        """
        if not self.enabled:
            return True, self.requests_per_minute, self.requests_per_hour

        minute_count = self._minute_windows[key].record()
        hour_count = self._hour_windows[key].record()

        remaining_minute = max(0, self.requests_per_minute - minute_count)
        remaining_hour = max(0, self.requests_per_hour - hour_count)

        allowed = minute_count <= self.requests_per_minute and \
                  hour_count <= self.requests_per_hour

        if not allowed:
            logger.info(
                "Rate limit exceeded for key=%s (minute=%d/%d, hour=%d/%d)",
                key, minute_count, self.requests_per_minute,
                hour_count, self.requests_per_hour,
            )

        return allowed, remaining_minute, remaining_hour

    def get_status(self, key: str = "global") -> Dict:
        """Get current rate limit status for a key.

        Returns:
            Dict with current counts and limits.
        """
        return {
            "enabled": self.enabled,
            "key": key,
            "minute": {
                "count": self._minute_windows[key].count,
                "limit": self.requests_per_minute,
            },
            "hour": {
                "count": self._hour_windows[key].count,
                "limit": self.requests_per_hour,
            },
        }

    def cleanup(self, max_keys: int = 10000) -> None:
        """Remove stale keys to prevent memory leaks.

        Args:
            max_keys: Maximum number of keys to keep per window.
        """
        with self._lock:
            if len(self._minute_windows) > max_keys:
                # Remove keys with zero count
                stale = [
                    k for k, v in self._minute_windows.items()
                    if v.count == 0
                ]
                for k in stale[:max_keys // 2]:
                    del self._minute_windows[k]

            if len(self._hour_windows) > max_keys:
                stale = [
                    k for k, v in self._hour_windows.items()
                    if v.count == 0
                ]
                for k in stale[:max_keys // 2]:
                    del self._hour_windows[k]

    def reset(self) -> None:
        """Reset all rate limit counters."""
        self._minute_windows.clear()
        self._hour_windows.clear()
