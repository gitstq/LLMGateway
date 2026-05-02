"""
Router and load balancer for LLMGateway.

Handles model-to-backend routing, load balancing strategies
(round-robin, random, weighted), health checking, and automatic failover.
"""

import logging
import random
import threading
import time
from typing import Any, Dict, List, Optional

from .backends.base import BaseBackend, BackendError
from .backends import create_backend

logger = logging.getLogger(__name__)


class Router:
    """Routes requests to appropriate backends with load balancing and failover.

    Supports three load balancing strategies:
        - round-robin: Sequential cycling through backends
        - random: Random backend selection
        - weighted: Weighted random selection based on configured weights
    """

    def __init__(self, backends_config: List[Dict[str, Any]],
                 strategy: str = "weighted",
                 fallback: bool = True,
                 health_check_interval: int = 30):
        """Initialize router with backend configurations.

        Args:
            backends_config: List of backend configuration dicts.
            strategy: Load balancing strategy ('round-robin', 'random', 'weighted').
            fallback: Whether to try alternate backends on failure.
            health_check_interval: Seconds between health checks.
        """
        self._strategy = strategy
        self._fallback = fallback
        self._health_check_interval = health_check_interval

        # Create backend instances
        self._backends: List[BaseBackend] = []
        self._model_to_backends: Dict[str, List[BaseBackend]] = {}

        for cfg in backends_config:
            try:
                backend = create_backend(cfg)
                self._backends.append(backend)
                # Register models
                for model in backend.models:
                    if model not in self._model_to_backends:
                        self._model_to_backends[model] = []
                    self._model_to_backends[model].append(backend)
                logger.info("Registered backend: %s (type=%s, models=%s)",
                            backend.name, cfg.get("type"), backend.models)
            except Exception as e:
                logger.error("Failed to create backend %s: %s",
                             cfg.get("name", "unknown"), e)

        # Round-robin state
        self._rr_index = 0
        self._rr_lock = threading.Lock()

        # Health check thread
        self._health_check_thread: Optional[threading.Thread] = None
        self._health_check_running = False

    def start_health_checks(self) -> None:
        """Start the background health check thread."""
        if self._health_check_running:
            return
        self._health_check_running = True
        self._health_check_thread = threading.Thread(
            target=self._health_check_loop,
            daemon=True,
            name="health-check",
        )
        self._health_check_thread.start()
        logger.info("Health check thread started (interval=%ds)",
                    self._health_check_interval)

    def stop_health_checks(self) -> None:
        """Stop the background health check thread."""
        self._health_check_running = False
        if self._health_check_thread:
            self._health_check_thread.join(timeout=5)

    def _health_check_loop(self) -> None:
        """Periodically check health of all backends."""
        while self._health_check_running:
            for backend in self._backends:
                try:
                    healthy = backend.health_check()
                    if healthy:
                        backend.mark_healthy()
                    else:
                        backend.mark_unhealthy("Health check failed")
                except Exception as e:
                    logger.debug("Health check error for %s: %s",
                                 backend.name, e)
                    backend.mark_unhealthy(str(e))

            # Sleep in small intervals to allow quick shutdown
            for _ in range(self._health_check_interval):
                if not self._health_check_running:
                    break
                time.sleep(1)

    def route(self, model: str) -> BaseBackend:
        """Select the best backend for a given model.

        Args:
            model: The model name to route.

        Returns:
            A BaseBackend instance.

        Raises:
            BackendError: If no healthy backend is available for the model.
        """
        candidates = self._model_to_backends.get(model, [])
        if not candidates:
            # Try to find any backend that might support this model
            raise BackendError(
                f"No backend configured for model: {model}",
                status_code=404,
            )

        # Filter to healthy backends
        healthy = [b for b in candidates if b.is_healthy]
        if not healthy:
            # If no healthy backends and fallback is disabled, raise error
            if not self._fallback:
                raise BackendError(
                    f"No healthy backend available for model: {model}",
                    status_code=503,
                )
            # With fallback, try unhealthy backends as last resort
            healthy = candidates
            logger.warning(
                "All backends unhealthy for model %s, attempting fallback",
                model,
            )

        return self._select_backend(healthy)

    def _select_backend(self, backends: List[BaseBackend]) -> BaseBackend:
        """Select a backend using the configured strategy.

        Args:
            backends: List of candidate backends.

        Returns:
            Selected backend.
        """
        if len(backends) == 1:
            return backends[0]

        if self._strategy == "round-robin":
            return self._select_round_robin(backends)
        elif self._strategy == "random":
            return self._select_random(backends)
        elif self._strategy == "weighted":
            return self._select_weighted(backends)
        else:
            # Fallback to random for unknown strategies
            logger.warning("Unknown strategy '%s', using random", self._strategy)
            return self._select_random(backends)

    def _select_round_robin(self, backends: List[BaseBackend]) -> BaseBackend:
        """Select backend using round-robin strategy."""
        with self._rr_lock:
            idx = self._rr_index % len(backends)
            self._rr_index += 1
            return backends[idx]

    @staticmethod
    def _select_random(backends: List[BaseBackend]) -> BaseBackend:
        """Select backend using random strategy."""
        return random.choice(backends)

    @staticmethod
    def _select_weighted(backends: List[BaseBackend]) -> BaseBackend:
        """Select backend using weighted random strategy.

        Backends with higher weights are more likely to be selected.
        """
        weights = [max(b.weight, 1) for b in backends]
        return random.choices(backends, weights=weights, k=1)[0]

    def get_all_models(self) -> List[Dict[str, Any]]:
        """Get a list of all available models across all backends.

        Returns:
            List of dicts with model info (id, backend names).
        """
        models = {}
        for backend in self._backends:
            for model in backend.models:
                if model not in models:
                    models[model] = {
                        "id": model,
                        "object": "model",
                        "owned_by": backend.name,
                        "backends": [],
                    }
                models[model]["backends"].append(backend.name)

        return list(models.values())

    def get_backend_status(self) -> List[Dict[str, Any]]:
        """Get status of all backends.

        Returns:
            List of backend status dicts.
        """
        return [b.stats for b in self._backends]

    @property
    def backend_count(self) -> int:
        """Return the number of configured backends."""
        return len(self._backends)

    @property
    def model_count(self) -> int:
        """Return the number of unique models."""
        return len(self._model_to_backends)
