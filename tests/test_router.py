"""
Tests for the router and load balancing logic.
"""

import os
import sys
import unittest
from unittest.mock import MagicMock, patch

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from llmgateway.router import Router
from llmgateway.backends.base import BaseBackend, BackendError


class MockBackend(BaseBackend):
    """Mock backend for testing."""

    def __init__(self, name, models, weight=1, healthy=True):
        config = {
            "name": name,
            "api_key": "test-key",
            "models": models,
            "weight": weight,
        }
        super().__init__(config)
        self._mock_healthy = healthy

    def chat_completion(self, messages, model, **kwargs):
        return {"id": "test", "choices": []}

    def stream_chat_completion(self, messages, model, **kwargs):
        yield "data: {}\n\n"
        yield "data: [DONE]\n\n"

    def health_check(self):
        return self._mock_healthy

    def set_healthy(self, healthy):
        self._mock_healthy = healthy
        if healthy:
            self.mark_healthy()
        else:
            self.mark_unhealthy("test")


class TestRouter(unittest.TestCase):
    """Tests for the Router class."""

    def _create_router(self, strategy="weighted", fallback=True):
        """Helper to create a router with mock backends."""
        configs = [
            {"name": "backend-a", "type": "openai", "api_key": "k",
             "models": ["gpt-4", "gpt-3.5"], "weight": 5},
            {"name": "backend-b", "type": "openai", "api_key": "k",
             "models": ["gpt-4", "claude-3"], "weight": 3},
            {"name": "backend-c", "type": "ollama", "api_key": "",
             "models": ["llama3"], "weight": 1},
        ]
        return Router(configs, strategy=strategy, fallback=fallback,
                      health_check_interval=0)

    def test_model_routing(self):
        """Test that models are routed to correct backends."""
        router = self._create_router()

        # gpt-4 should be routable to backend-a or backend-b
        backend = router.route("gpt-4")
        self.assertIn(backend.name, ["backend-a", "backend-b"])

        # llama3 should route to backend-c
        backend = router.route("llama3")
        self.assertEqual(backend.name, "backend-c")

    def test_unknown_model_raises_error(self):
        """Test that unknown model raises BackendError."""
        router = self._create_router()
        with self.assertRaises(BackendError) as ctx:
            router.route("nonexistent-model")
        self.assertEqual(ctx.exception.status_code, 404)

    def test_round_robin_strategy(self):
        """Test round-robin load balancing."""
        router = self._create_router(strategy="round-robin")

        # For gpt-4, backends are [backend-a, backend-b]
        # Round-robin should alternate
        backends = [router.route("gpt-4").name for _ in range(4)]
        self.assertEqual(backends[0], "backend-a")
        self.assertEqual(backends[1], "backend-b")
        self.assertEqual(backends[2], "backend-a")
        self.assertEqual(backends[3], "backend-b")

    def test_single_backend_no_balance(self):
        """Test that single backend is always selected."""
        router = self._create_router()
        for _ in range(10):
            backend = router.route("llama3")
            self.assertEqual(backend.name, "backend-c")

    def test_fallback_on_unhealthy(self):
        """Test fallback to next backend when primary is unhealthy."""
        router = self._create_router(strategy="round-robin", fallback=True)

        # Mark backend-a as unhealthy
        for b in router._backends:
            if b.name == "backend-a":
                b.mark_unhealthy("test failure")

        # gpt-4 should now only route to backend-b
        for _ in range(5):
            backend = router.route("gpt-4")
            self.assertEqual(backend.name, "backend-b")

    def test_no_fallback_raises_error(self):
        """Test that without fallback, all unhealthy raises error."""
        router = self._create_router(strategy="round-robin", fallback=False)

        # Mark all gpt-4 backends as unhealthy
        for b in router._backends:
            if b.name in ("backend-a", "backend-b"):
                b.mark_unhealthy("test failure")

        with self.assertRaises(BackendError) as ctx:
            router.route("gpt-4")
        self.assertEqual(ctx.exception.status_code, 503)

    def test_get_all_models(self):
        """Test listing all models."""
        router = self._create_router()
        models = router.get_all_models()
        model_ids = {m["id"] for m in models}
        self.assertIn("gpt-4", model_ids)
        self.assertIn("gpt-3.5", model_ids)
        self.assertIn("claude-3", model_ids)
        self.assertIn("llama3", model_ids)

    def test_backend_count(self):
        """Test backend and model count."""
        router = self._create_router()
        self.assertEqual(router.backend_count, 3)
        self.assertEqual(router.model_count, 4)  # gpt-4, gpt-3.5, claude-3, llama3

    def test_weighted_strategy_distribution(self):
        """Test that weighted strategy produces reasonable distribution."""
        router = self._create_router(strategy="weighted")
        counts = {}
        n = 1000
        for _ in range(n):
            backend = router.route("gpt-4")
            counts[backend.name] = counts.get(backend.name, 0) + 1

        # backend-a (weight=5) should be selected more than backend-b (weight=3)
        self.assertGreater(counts.get("backend-a", 0), counts.get("backend-b", 0))

    def test_random_strategy(self):
        """Test random strategy doesn't crash and selects valid backends."""
        router = self._create_router(strategy="random")
        valid_names = {"backend-a", "backend-b"}
        for _ in range(100):
            backend = router.route("gpt-4")
            self.assertIn(backend.name, valid_names)

    def test_get_backend_status(self):
        """Test backend status reporting."""
        router = self._create_router()
        statuses = router.get_backend_status()
        self.assertEqual(len(statuses), 3)
        for s in statuses:
            self.assertIn("name", s)
            self.assertIn("healthy", s)
            self.assertIn("total_requests", s)


if __name__ == "__main__":
    unittest.main()
