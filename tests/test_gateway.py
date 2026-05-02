"""
Tests for the HTTP gateway server.
"""

import json
import os
import sys
import threading
import time
import unittest
from http.client import HTTPConnection
from io import BytesIO

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from llmgateway.config import Config
from llmgateway.gateway import GatewayServer, GatewayHandler
from llmgateway.middleware.ratelimit import RateLimiter
from llmgateway.middleware.stats import StatsCollector
from llmgateway.router import Router
from llmgateway.utils import build_error_response


class TestGatewayHandler(unittest.TestCase):
    """Tests for the gateway HTTP handler."""

    @classmethod
    def setUpClass(cls):
        """Start a test gateway server."""
        # Create a minimal config
        yaml_content = """
server:
  host: "127.0.0.1"
  port: 19876
  dashboard_port: 19877
  log_level: "WARNING"

backends:
  - name: "test-openai"
    type: "openai"
    base_url: "https://api.openai.com"
    api_key: "sk-test"
    models: ["gpt-4", "gpt-3.5-turbo"]
    weight: 5
    timeout: 10

  - name: "test-ollama"
    type: "ollama"
    base_url: "http://localhost:11434"
    models: ["llama3"]
    weight: 1
    timeout: 5

routing:
  strategy: "round-robin"
  fallback: true
  health_check_interval: 0

rate_limit:
  enabled: true
  requests_per_minute: 100
  requests_per_hour: 1000

stats:
  enabled: true
  retention_hours: 1
"""
        import tempfile
        with tempfile.NamedTemporaryFile(
            mode="w", suffix=".yaml", delete=False
        ) as f:
            f.write(yaml_content)
            f.flush()
            cls._config = Config(f.name)
            cls._config_path = f.name

        cls._server = GatewayServer(cls._config)
        cls._thread = threading.Thread(
            target=cls._server.server.serve_forever,
            daemon=True,
        )
        cls._thread.start()
        time.sleep(0.5)  # Give server time to start

    @classmethod
    def tearDownClass(cls):
        """Stop the test server."""
        cls._server.server.shutdown()
        if cls._config_path:
            os.unlink(cls._config_path)

    def _request(self, method, path, body=None, headers=None):
        """Helper to make an HTTP request to the test server."""
        conn = HTTPConnection("127.0.0.1", 19876, timeout=5)
        hdrs = headers or {}
        if body:
            hdrs["Content-Type"] = "application/json"
        conn.request(method, path, body=body, headers=hdrs)
        resp = conn.getresponse()
        data = resp.read().decode("utf-8")
        conn.close()
        return resp.status, data, resp.getheaders()

    def test_health_endpoint(self):
        """Test GET /health returns status."""
        status, data, _ = self._request("GET", "/health")
        self.assertEqual(status, 200)
        result = json.loads(data)
        self.assertIn("status", result)
        self.assertIn("backends", result)

    def test_list_models(self):
        """Test GET /v1/models returns model list."""
        status, data, _ = self._request("GET", "/v1/models")
        self.assertEqual(status, 200)
        result = json.loads(data)
        self.assertEqual(result["object"], "list")
        self.assertIn("data", result)
        model_ids = [m["id"] for m in result["data"]]
        self.assertIn("gpt-4", model_ids)
        self.assertIn("gpt-3.5-turbo", model_ids)
        self.assertIn("llama3", model_ids)

    def test_chat_completions_missing_body(self):
        """Test POST /v1/chat/completions with empty body returns error."""
        status, data, _ = self._request("POST", "/v1/chat/completions", body="")
        self.assertEqual(status, 400)
        result = json.loads(data)
        self.assertIn("error", result)

    def test_chat_completions_invalid_json(self):
        """Test POST with invalid JSON returns error."""
        status, data, _ = self._request(
            "POST", "/v1/chat/completions",
            body="not json",
            headers={"Content-Type": "application/json", "Content-Length": "8"},
        )
        self.assertEqual(status, 400)
        result = json.loads(data)
        self.assertIn("error", result)

    def test_chat_completions_missing_model(self):
        """Test POST without model parameter returns error."""
        body = json.dumps({"messages": [{"role": "user", "content": "hi"}]})
        status, data, _ = self._request("POST", "/v1/chat/completions", body=body)
        self.assertEqual(status, 400)
        result = json.loads(data)
        self.assertIn("error", result)

    def test_chat_completions_unknown_model(self):
        """Test POST with unknown model returns 404."""
        body = json.dumps({
            "model": "nonexistent-model",
            "messages": [{"role": "user", "content": "hi"}],
        })
        status, data, _ = self._request("POST", "/v1/chat/completions", body=body)
        self.assertEqual(status, 404)
        result = json.loads(data)
        self.assertIn("error", result)

    def test_cors_headers(self):
        """Test that CORS headers are present."""
        status, data, headers = self._request("GET", "/v1/models")
        header_dict = dict(headers)
        self.assertEqual(header_dict.get("Access-Control-Allow-Origin"), "*")

    def test_options_preflight(self):
        """Test OPTIONS preflight request."""
        status, data, _ = self._request("OPTIONS", "/v1/chat/completions")
        self.assertEqual(status, 204)

    def test_not_found(self):
        """Test unknown endpoint returns 404."""
        status, data, _ = self._request("GET", "/v1/nonexistent")
        self.assertEqual(status, 404)

    def test_rate_limiting(self):
        """Test that rate limiting works after many requests."""
        # Reset rate limiter and set a very low limit
        GatewayHandler.rate_limiter.reset()
        original_rpm = GatewayHandler.rate_limiter.requests_per_minute
        GatewayHandler.rate_limiter.requests_per_minute = 5

        try:
            # Make 5 POST requests (should all pass rate limit)
            for i in range(5):
                body = json.dumps({
                    "model": "nonexistent-model",  # Use unknown model to avoid real API calls
                    "messages": [{"role": "user", "content": "hi"}],
                })
                status, _, _ = self._request("POST", "/v1/chat/completions", body=body)
                # Should be 404 (unknown model) not 429 (rate limited)
                self.assertEqual(status, 404, f"Request {i+1} should not be rate limited yet")

            # 6th request should be rate limited (429)
            body = json.dumps({
                "model": "nonexistent-model",
                "messages": [{"role": "user", "content": "hi"}],
            })
            status, data, _ = self._request("POST", "/v1/chat/completions", body=body)
            self.assertEqual(status, 429, "6th request should be rate limited")
        finally:
            # Restore original limit
            GatewayHandler.rate_limiter.requests_per_minute = original_rpm
            GatewayHandler.rate_limiter.reset()


class TestStatsCollector(unittest.TestCase):
    """Tests for the StatsCollector."""

    def test_record_and_summary(self):
        """Test recording requests and getting summary."""
        stats = StatsCollector(enabled=True, retention_hours=1)
        stats.record_request(
            request_id="test-1",
            model="gpt-4",
            backend="openai",
            status_code=200,
            latency=0.5,
            prompt_tokens=10,
            completion_tokens=20,
            total_tokens=30,
        )
        summary = stats.get_summary()
        self.assertEqual(summary["total_requests"], 1)
        self.assertEqual(summary["successful_requests"], 1)
        self.assertEqual(summary["total_tokens"], 30)

    def test_failed_request(self):
        """Test recording failed requests."""
        stats = StatsCollector(enabled=True, retention_hours=1)
        stats.record_request(
            request_id="test-2",
            model="gpt-4",
            backend="openai",
            status_code=500,
            latency=0.1,
            error="Internal error",
        )
        summary = stats.get_summary()
        self.assertEqual(summary["failed_requests"], 1)
        self.assertEqual(summary["success_rate"], 0.0)

    def test_recent_requests(self):
        """Test getting recent requests."""
        stats = StatsCollector(enabled=True, retention_hours=1)
        for i in range(10):
            stats.record_request(
                request_id=f"req-{i}",
                model="gpt-4",
                backend="openai",
                status_code=200,
                latency=0.1 * i,
            )
        recent = stats.get_recent_requests(limit=5)
        self.assertEqual(len(recent), 5)
        # Most recent first
        self.assertEqual(recent[0]["request_id"], "req-9")

    def test_disabled_stats(self):
        """Test that disabled stats collector doesn't record."""
        stats = StatsCollector(enabled=False)
        stats.record_request(request_id="test", model="gpt-4",
                             backend="openai", status_code=200, latency=0.1)
        summary = stats.get_summary()
        self.assertEqual(summary["total_requests"], 0)

    def test_cleanup(self):
        """Test that old records are cleaned up."""
        stats = StatsCollector(enabled=True, retention_hours=0)
        # retention_hours=0 means retention_seconds=0, so all records expire
        stats.record_request(
            request_id="old",
            model="gpt-4",
            backend="openai",
            status_code=200,
            latency=0.1,
        )
        removed = stats.cleanup()
        self.assertEqual(removed, 1)
        recent = stats.get_recent_requests()
        self.assertEqual(len(recent), 0)


class TestRateLimiter(unittest.TestCase):
    """Tests for the RateLimiter."""

    def test_allows_under_limit(self):
        """Test that requests under the limit are allowed."""
        limiter = RateLimiter(enabled=True, requests_per_minute=10,
                              requests_per_hour=100)
        for _ in range(5):
            allowed, _, _ = limiter.check("test-key")
            self.assertTrue(allowed)

    def test_blocks_over_limit(self):
        """Test that requests over the limit are blocked."""
        limiter = RateLimiter(enabled=True, requests_per_minute=5,
                              requests_per_hour=100)
        for _ in range(5):
            limiter.check("test-key")
        # 6th request should be blocked
        allowed, _, _ = limiter.check("test-key")
        self.assertFalse(allowed)

    def test_disabled_allows_all(self):
        """Test that disabled limiter allows all requests."""
        limiter = RateLimiter(enabled=False, requests_per_minute=1)
        for _ in range(100):
            allowed, _, _ = limiter.check("test-key")
            self.assertTrue(allowed)

    def test_separate_keys(self):
        """Test that different keys have separate limits."""
        limiter = RateLimiter(enabled=True, requests_per_minute=2,
                              requests_per_hour=100)
        for _ in range(2):
            limiter.check("key-a")
        # key-a should be blocked
        allowed, _, _ = limiter.check("key-a")
        self.assertFalse(allowed)
        # key-b should still be allowed
        allowed, _, _ = limiter.check("key-b")
        self.assertTrue(allowed)

    def test_reset(self):
        """Test resetting the rate limiter."""
        limiter = RateLimiter(enabled=True, requests_per_minute=1)
        limiter.check("test-key")
        limiter.check("test-key")
        allowed, _, _ = limiter.check("test-key")
        self.assertFalse(allowed)
        limiter.reset()
        allowed, _, _ = limiter.check("test-key")
        self.assertTrue(allowed)


if __name__ == "__main__":
    unittest.main()
