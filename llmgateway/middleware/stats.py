"""
Statistics collector for LLMGateway.

Tracks request counts, token usage, latency, and per-model/per-backend
statistics. Data is stored in memory and periodically cleaned up.
"""

import logging
import threading
import time
from collections import defaultdict
from typing import Any, Dict, List, Optional

logger = logging.getLogger(__name__)


class RequestRecord:
    """A single request record for logging and analysis."""

    __slots__ = (
        "request_id", "timestamp", "model", "backend",
        "status_code", "latency", "prompt_tokens",
        "completion_tokens", "total_tokens", "error",
        "client_ip", "stream",
    )

    def __init__(self, **kwargs):
        self.request_id = kwargs.get("request_id", "")
        self.timestamp = kwargs.get("timestamp", time.time())
        self.model = kwargs.get("model", "")
        self.backend = kwargs.get("backend", "")
        self.status_code = kwargs.get("status_code", 0)
        self.latency = kwargs.get("latency", 0.0)
        self.prompt_tokens = kwargs.get("prompt_tokens", 0)
        self.completion_tokens = kwargs.get("completion_tokens", 0)
        self.total_tokens = kwargs.get("total_tokens", 0)
        self.error = kwargs.get("error", "")
        self.client_ip = kwargs.get("client_ip", "")
        self.stream = kwargs.get("stream", False)

    def to_dict(self) -> Dict[str, Any]:
        """Convert to a plain dict for serialization."""
        return {
            "request_id": self.request_id,
            "timestamp": self.timestamp,
            "model": self.model,
            "backend": self.backend,
            "status_code": self.status_code,
            "latency": round(self.latency, 3),
            "prompt_tokens": self.prompt_tokens,
            "completion_tokens": self.completion_tokens,
            "total_tokens": self.total_tokens,
            "error": self.error,
            "client_ip": self.client_ip,
            "stream": self.stream,
        }


class StatsCollector:
    """Collects and aggregates request statistics.

    Thread-safe implementation with periodic cleanup of old records.
    """

    def __init__(self, enabled: bool = True, retention_hours: int = 24):
        """Initialize stats collector.

        Args:
            enabled: Whether statistics collection is active.
            retention_hours: Hours to retain request records.
        """
        self.enabled = enabled
        self.retention_seconds = retention_hours * 3600

        self._records: List[RequestRecord] = []
        self._lock = threading.Lock()

        # Aggregate counters
        self._total_requests = 0
        self._successful_requests = 0
        self._failed_requests = 0
        self._total_prompt_tokens = 0
        self._total_completion_tokens = 0
        self._total_latency = 0.0

        # Per-model stats
        self._model_stats: Dict[str, Dict[str, Any]] = defaultdict(
            lambda: {
                "requests": 0,
                "success": 0,
                "tokens": 0,
                "total_latency": 0.0,
            }
        )

        # Per-backend stats
        self._backend_stats: Dict[str, Dict[str, Any]] = defaultdict(
            lambda: {
                "requests": 0,
                "success": 0,
                "tokens": 0,
                "total_latency": 0.0,
            }
        )

    def record_request(self, **kwargs) -> None:
        """Record a completed request.

        Args:
            **kwargs: Fields matching RequestRecord attributes.
        """
        if not self.enabled:
            return

        record = RequestRecord(**kwargs)

        with self._lock:
            self._records.append(record)
            self._total_requests += 1

            if record.status_code and 200 <= record.status_code < 400:
                self._successful_requests += 1
                self._model_stats[record.model]["success"] += 1
                self._backend_stats[record.backend]["success"] += 1
            else:
                self._failed_requests += 1

            self._total_prompt_tokens += record.prompt_tokens
            self._total_completion_tokens += record.completion_tokens
            self._total_latency += record.latency

            # Per-model stats
            ms = self._model_stats[record.model]
            ms["requests"] += 1
            ms["tokens"] += record.total_tokens
            ms["total_latency"] += record.latency

            # Per-backend stats
            bs = self._backend_stats[record.backend]
            bs["requests"] += 1
            bs["tokens"] += record.total_tokens
            bs["total_latency"] += record.latency

    def get_summary(self) -> Dict[str, Any]:
        """Get a summary of all statistics.

        Returns:
            Dict with aggregated statistics.
        """
        with self._lock:
            avg_latency = (
                self._total_latency / self._total_requests
                if self._total_requests > 0
                else 0.0
            )
            success_rate = (
                (self._successful_requests / self._total_requests * 100)
                if self._total_requests > 0
                else 0.0
            )

            return {
                "enabled": self.enabled,
                "total_requests": self._total_requests,
                "successful_requests": self._successful_requests,
                "failed_requests": self._failed_requests,
                "success_rate": round(success_rate, 1),
                "avg_latency": round(avg_latency, 3),
                "total_prompt_tokens": self._total_prompt_tokens,
                "total_completion_tokens": self._total_completion_tokens,
                "total_tokens": self._total_prompt_tokens + self._total_completion_tokens,
                "models": dict(self._model_stats),
                "backends": dict(self._backend_stats),
            }

    def get_recent_requests(self, limit: int = 50) -> List[Dict[str, Any]]:
        """Get the most recent request records.

        Args:
            limit: Maximum number of records to return.

        Returns:
            List of request record dicts, newest first.
        """
        with self._lock:
            records = self._records[-limit:]
            return [r.to_dict() for r in reversed(records)]

    def get_model_stats(self) -> Dict[str, Any]:
        """Get per-model statistics."""
        with self._lock:
            result = {}
            for model, stats in self._model_stats.items():
                avg_lat = (
                    stats["total_latency"] / stats["requests"]
                    if stats["requests"] > 0
                    else 0.0
                )
                result[model] = {
                    "requests": stats["requests"],
                    "success": stats["success"],
                    "tokens": stats["tokens"],
                    "avg_latency": round(avg_lat, 3),
                }
            return result

    def get_backend_stats(self) -> Dict[str, Any]:
        """Get per-backend statistics."""
        with self._lock:
            result = {}
            for backend, stats in self._backend_stats.items():
                avg_lat = (
                    stats["total_latency"] / stats["requests"]
                    if stats["requests"] > 0
                    else 0.0
                )
                result[backend] = {
                    "requests": stats["requests"],
                    "success": stats["success"],
                    "tokens": stats["tokens"],
                    "avg_latency": round(avg_lat, 3),
                }
            return result

    def cleanup(self) -> int:
        """Remove expired records based on retention period.

        Returns:
            Number of records removed.
        """
        if not self.enabled:
            return 0

        cutoff = time.time() - self.retention_seconds
        removed = 0

        with self._lock:
            original_len = len(self._records)
            self._records = [r for r in self._records if r.timestamp > cutoff]
            removed = original_len - len(self._records)

        if removed > 0:
            logger.debug("Cleaned up %d expired request records", removed)

        return removed

    def reset(self) -> None:
        """Reset all statistics."""
        with self._lock:
            self._records.clear()
            self._total_requests = 0
            self._successful_requests = 0
            self._failed_requests = 0
            self._total_prompt_tokens = 0
            self._total_completion_tokens = 0
            self._total_latency = 0.0
            self._model_stats.clear()
            self._backend_stats.clear()
