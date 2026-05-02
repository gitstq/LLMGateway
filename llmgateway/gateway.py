"""
Core HTTP gateway server for LLMGateway.

Implements an OpenAI-compatible API server using Python's built-in
http.server module. Handles chat completions, model listing, and
streaming SSE responses.
"""

import json
import logging
import threading
import time
from http.server import HTTPServer, BaseHTTPRequestHandler


class ReuseHTTPServer(HTTPServer):
    """HTTPServer with SO_REUSEADDR enabled to allow quick restarts."""
    allow_reuse_address = True
from typing import Any, Dict, Optional, Tuple

from .config import Config
from .router import Router
from .backends.base import BackendError
from .middleware.ratelimit import RateLimiter
from .middleware.stats import StatsCollector
from .utils import (
    generate_request_id,
    safe_json_loads,
    format_elapsed,
    build_error_response,
)

logger = logging.getLogger(__name__)


class GatewayHandler(BaseHTTPRequestHandler):
    """HTTP request handler implementing OpenAI-compatible API endpoints.

    Supported endpoints:
        - POST /v1/chat/completions  - Chat completion (streaming & non-streaming)
        - GET  /v1/models             - List available models
        - GET  /health                - Health check
    """

    # Class-level references set by GatewayServer before serving
    router: Router = None  # type: ignore
    rate_limiter: RateLimiter = None  # type: ignore
    stats: StatsCollector = None  # type: ignore

    # Suppress default logging
    def log_message(self, format, *args):
        """Override to use our logger instead of stderr."""
        logger.debug("HTTP: %s - %s", self.client_address[0], format % args)

    def _send_json(self, data: Dict[str, Any], status_code: int = 200) -> None:
        """Send a JSON response with proper headers."""
        body = json.dumps(data).encode("utf-8")
        self.send_response(status_code)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self._send_cors_headers()
        self.end_headers()
        self.wfile.write(body)

    def _send_cors_headers(self) -> None:
        """Send CORS headers for cross-origin requests."""
        self.send_header("Access-Control-Allow-Origin", "*")
        self.send_header("Access-Control-Allow-Methods",
                         "GET, POST, OPTIONS")
        self.send_header("Access-Control-Allow-Headers",
                         "Content-Type, Authorization, X-API-Key")
        self.send_header("Access-Control-Max-Age", "86400")

    def _get_client_ip(self) -> str:
        """Extract client IP address, handling proxied requests."""
        forwarded = self.headers.get("X-Forwarded-For", "")
        if forwarded:
            return forwarded.split(",")[0].strip()
        return self.client_address[0]

    def _get_api_key(self) -> str:
        """Extract API key from Authorization header or X-API-Key header."""
        auth = self.headers.get("Authorization", "")
        if auth.startswith("Bearer "):
            return auth[7:].strip()
        x_key = self.headers.get("X-API-Key", "")
        if x_key:
            return x_key.strip()
        return ""

    def _check_rate_limit(self) -> Tuple[bool, int, int]:
        """Check rate limit for the current request.

        Returns:
            Tuple of (allowed, remaining_minute, remaining_hour).
        """
        if not self.rate_limiter or not self.rate_limiter.enabled:
            return True, 0, 0

        # Use API key if available, otherwise use IP
        key = self._get_api_key() or self._get_client_ip()
        return self.rate_limiter.check(key)

    def do_OPTIONS(self) -> None:
        """Handle CORS preflight requests."""
        self.send_response(204)
        self._send_cors_headers()
        self.end_headers()

    def do_GET(self) -> None:
        """Handle GET requests."""
        if self.path == "/v1/models" or self.path == "/v1/models/":
            self._handle_list_models()
        elif self.path == "/health":
            self._handle_health()
        else:
            self._send_json(build_error_response(
                f"Not found: {self.path}", "not_found", 404
            ), 404)

    def do_POST(self) -> None:
        """Handle POST requests."""
        if self.path == "/v1/chat/completions" or \
           self.path == "/v1/chat/completions/":
            self._handle_chat_completions()
        else:
            self._send_json(build_error_response(
                f"Not found: {self.path}", "not_found", 404
            ), 404)

    def _handle_health(self) -> None:
        """Handle health check endpoint."""
        backend_statuses = self.router.get_backend_status() if self.router else []
        all_healthy = all(b["healthy"] for b in backend_statuses)

        self._send_json({
            "status": "healthy" if all_healthy else "degraded",
            "backends": backend_statuses,
            "timestamp": time.time(),
        }, 200 if all_healthy else 503)

    def _handle_list_models(self) -> None:
        """Handle GET /v1/models - return list of available models."""
        request_id = generate_request_id()
        start_time = time.time()

        try:
            models = self.router.get_all_models()
            response = {
                "object": "list",
                "data": models,
            }
            self._send_json(response)

            if self.stats:
                self.stats.record_request(
                    request_id=request_id,
                    timestamp=start_time,
                    model="",
                    backend="",
                    status_code=200,
                    latency=time.time() - start_time,
                    client_ip=self._get_client_ip(),
                )
        except Exception as e:
            logger.error("Error listing models: %s", e, exc_info=True)
            self._send_json(build_error_response(str(e), "server_error", 500), 500)

    def _handle_chat_completions(self) -> None:
        """Handle POST /v1/chat/completions."""
        request_id = generate_request_id()
        start_time = time.time()
        client_ip = self._get_client_ip()

        # Check rate limit
        allowed, remaining_min, remaining_hr = self._check_rate_limit()
        if not allowed:
            logger.warning("Rate limit exceeded for %s", client_ip)
            self._send_json(build_error_response(
                "Rate limit exceeded. Please slow down.",
                "rate_limit_error", 429
            ), 429)
            return

        # Read request body
        content_length = int(self.headers.get("Content-Length", 0))
        if content_length == 0:
            self._send_json(build_error_response(
                "Request body is empty", "invalid_request_error", 400
            ), 400)
            return

        try:
            body = self.rfile.read(content_length)
        except Exception as e:
            self._send_json(build_error_response(
                f"Failed to read request body: {e}",
                "invalid_request_error", 400
            ), 400)
            return

        # Parse JSON
        data = safe_json_loads(body)
        if data is None:
            self._send_json(build_error_response(
                "Invalid JSON in request body",
                "invalid_request_error", 400
            ), 400)
            return

        # Extract parameters
        model = data.get("model", "")
        messages = data.get("messages", [])
        stream = data.get("stream", False)

        if not model:
            self._send_json(build_error_response(
                "Missing required parameter: model",
                "invalid_request_error", 400
            ), 400)
            return

        if not messages:
            self._send_json(build_error_response(
                "Missing required parameter: messages",
                "invalid_request_error", 400
            ), 400)
            return

        # Route to backend
        try:
            backend = self.router.route(model)
        except BackendError as e:
            self._send_json(build_error_response(
                str(e), "routing_error", e.status_code
            ), e.status_code)
            return

        logger.info(
            "[%s] %s -> %s (model=%s, stream=%s)",
            request_id, client_ip, backend.name, model, stream,
        )

        # Optional parameters
        kwargs = {}
        for key in ("temperature", "max_tokens", "top_p", "stop",
                     "presence_penalty", "frequency_penalty"):
            if key in data:
                kwargs[key] = data[key]

        # Execute request
        try:
            if stream:
                self._handle_streaming(
                    backend, model, messages, kwargs,
                    request_id, start_time, client_ip,
                )
            else:
                self._handle_non_streaming(
                    backend, model, messages, kwargs,
                    request_id, start_time, client_ip,
                )
        except BackendError as e:
            logger.error("[%s] Backend error: %s", request_id, e)
            self._send_json(build_error_response(
                str(e), "backend_error", e.status_code
            ), e.status_code)

            if self.stats:
                self.stats.record_request(
                    request_id=request_id,
                    timestamp=start_time,
                    model=model,
                    backend=backend.name,
                    status_code=e.status_code,
                    latency=time.time() - start_time,
                    error=str(e),
                    client_ip=client_ip,
                    stream=stream,
                )
        except Exception as e:
            logger.error("[%s] Unexpected error: %s", request_id, e,
                         exc_info=True)
            self._send_json(build_error_response(
                f"Internal server error: {e}",
                "server_error", 500
            ), 500)

            if self.stats:
                self.stats.record_request(
                    request_id=request_id,
                    timestamp=start_time,
                    model=model,
                    backend=backend.name,
                    status_code=500,
                    latency=time.time() - start_time,
                    error=str(e),
                    client_ip=client_ip,
                    stream=stream,
                )

    def _handle_non_streaming(
        self, backend, model, messages, kwargs,
        request_id, start_time, client_ip,
    ) -> None:
        """Handle a non-streaming chat completion request."""
        result = backend.chat_completion(messages, model, **kwargs)
        latency = time.time() - start_time

        logger.info(
            "[%s] Completed in %s (model=%s, backend=%s)",
            request_id, format_elapsed(latency), model, backend.name,
        )

        self._send_json(result)

        # Record stats
        if self.stats:
            usage = result.get("usage", {})
            self.stats.record_request(
                request_id=request_id,
                timestamp=start_time,
                model=model,
                backend=backend.name,
                status_code=200,
                latency=latency,
                prompt_tokens=usage.get("prompt_tokens", 0),
                completion_tokens=usage.get("completion_tokens", 0),
                total_tokens=usage.get("total_tokens", 0),
                client_ip=client_ip,
                stream=False,
            )

    def _handle_streaming(
        self, backend, model, messages, kwargs,
        request_id, start_time, client_ip,
    ) -> None:
        """Handle a streaming chat completion request with SSE."""
        # Send headers for SSE streaming
        self.send_response(200)
        self.send_header("Content-Type", "text/event-stream")
        self.send_header("Cache-Control", "no-cache")
        self.send_header("Connection", "keep-alive")
        self.send_header("X-Accel-Buffering", "no")
        self._send_cors_headers()
        self.end_headers()

        # Stream chunks from backend
        total_prompt_tokens = 0
        total_completion_tokens = 0
        chunk_count = 0

        try:
            for sse_data in backend.stream_chat_completion(
                messages, model, **kwargs
            ):
                self.wfile.write(sse_data.encode("utf-8"))
                self.wfile.flush()
                chunk_count += 1

                # Try to extract token counts from chunks
                if "data: " in sse_data and sse_data.strip() != "data: [DONE]":
                    try:
                        json_str = sse_data.split("data: ", 1)[1].strip()
                        chunk_data = json.loads(json_str)
                        usage = chunk_data.get("usage", {})
                        if usage:
                            total_prompt_tokens = usage.get("prompt_tokens", 0)
                            total_completion_tokens = usage.get(
                                "completion_tokens", 0
                            )
                    except (json.JSONDecodeError, IndexError):
                        pass

        except (BrokenPipeError, ConnectionResetError):
            logger.debug("[%s] Client disconnected during streaming", request_id)
        except Exception as e:
            logger.error("[%s] Streaming error: %s", request_id, e)

        latency = time.time() - start_time
        logger.info(
            "[%s] Stream completed in %s (%d chunks, model=%s, backend=%s)",
            request_id, format_elapsed(latency), chunk_count,
            model, backend.name,
        )

        # Record stats
        if self.stats:
            self.stats.record_request(
                request_id=request_id,
                timestamp=start_time,
                model=model,
                backend=backend.name,
                status_code=200,
                latency=latency,
                prompt_tokens=total_prompt_tokens,
                completion_tokens=total_completion_tokens,
                total_tokens=total_prompt_tokens + total_completion_tokens,
                client_ip=client_ip,
                stream=True,
            )


class GatewayServer:
    """Manages the gateway HTTP server lifecycle."""

    def __init__(self, config: Config):
        """Initialize gateway server with configuration.

        Args:
            config: Application configuration.
        """
        self.config = config

        # Initialize components
        self.rate_limiter = RateLimiter(
            enabled=config.rate_limit_enabled,
            requests_per_minute=config.requests_per_minute,
            requests_per_hour=config.requests_per_hour,
        )

        self.stats = StatsCollector(
            enabled=config.stats_enabled,
            retention_hours=config.stats_retention_hours,
        )

        self.router = Router(
            backends_config=config.backends,
            strategy=config.routing_strategy,
            fallback=config.routing_fallback,
            health_check_interval=config.health_check_interval,
        )

        # Inject references into handler class
        GatewayHandler.router = self.router
        GatewayHandler.rate_limiter = self.rate_limiter
        GatewayHandler.stats = self.stats

        # Create HTTP server
        self.server = ReuseHTTPServer(
            (config.server_host, config.server_port),
            GatewayHandler,
        )
        self.server.daemon_threads = True

    def start(self) -> None:
        """Start the gateway server (blocks until interrupted)."""
        # Start health checks
        self.router.start_health_checks()

        # Start stats cleanup thread
        cleanup_thread = threading.Thread(
            target=self._cleanup_loop,
            daemon=True,
            name="stats-cleanup",
        )
        cleanup_thread.start()

        logger.info(
            "Gateway server listening on %s:%d",
            self.config.server_host, self.config.server_port,
        )
        logger.info(
            "Available models: %s",
            [m["id"] for m in self.router.get_all_models()],
        )

        try:
            self.server.serve_forever()
        finally:
            self.router.stop_health_checks()
            self.server.server_close()
            logger.info("Gateway server stopped")

    def _cleanup_loop(self) -> None:
        """Periodically clean up expired stats and rate limit entries."""
        while True:
            time.sleep(300)  # Every 5 minutes
            try:
                self.stats.cleanup()
                self.rate_limiter.cleanup()
            except Exception as e:
                logger.debug("Cleanup error: %s", e)
