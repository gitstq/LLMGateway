"""
Base backend class defining the interface for all LLM backends.
"""

import json
import logging
import time
import urllib.request
import urllib.error
import ssl
from typing import Any, Dict, Generator, List, Optional

logger = logging.getLogger(__name__)


class BaseBackend:
    """Abstract base class for LLM backend implementations.

    All backends must implement:
        - chat_completion(): Non-streaming chat completion
        - stream_chat_completion(): Streaming chat completion (generator)
        - list_models(): Return available model names
        - health_check(): Check if the backend is reachable
    """

    def __init__(self, config: Dict[str, Any]):
        """Initialize backend with configuration.

        Args:
            config: Backend configuration dict containing name, api_key, models, etc.
        """
        self.name = config.get("name", "unnamed")
        self.api_key = config.get("api_key", "")
        self.models = config.get("models", [])
        self.weight = config.get("weight", 1)
        self.timeout = config.get("timeout", 60)
        self.max_retries = config.get("max_retries", 2)
        self.base_url = config.get("base_url", "").rstrip("/")

        # Health tracking
        self._healthy = True
        self._last_error: Optional[str] = None
        self._last_check_time: float = 0.0
        self._total_requests = 0
        self._failed_requests = 0

    def chat_completion(self, messages: List[Dict[str, Any]],
                        model: str, **kwargs) -> Dict[str, Any]:
        """Send a non-streaming chat completion request.

        Args:
            messages: List of message dicts with 'role' and 'content'.
            model: Model name to use.
            **kwargs: Additional parameters (temperature, max_tokens, etc.)

        Returns:
            Response dict in OpenAI-compatible format.

        Raises:
            BackendError: If the request fails.
        """
        raise NotImplementedError

    def stream_chat_completion(self, messages: List[Dict[str, Any]],
                               model: str, **kwargs) -> Generator[str, None, None]:
        """Send a streaming chat completion request.

        Args:
            messages: List of message dicts with 'role' and 'content'.
            model: Model name to use.
            **kwargs: Additional parameters.

        Yields:
            SSE-formatted data strings ("data: {...}\\n\\n").
        """
        raise NotImplementedError

    def list_models(self) -> List[str]:
        """Return list of available model names."""
        return list(self.models)

    def health_check(self) -> bool:
        """Check if the backend is healthy and reachable.

        Returns:
            True if the backend is healthy, False otherwise.
        """
        raise NotImplementedError

    def mark_healthy(self) -> None:
        """Mark this backend as healthy."""
        self._healthy = True
        self._last_error = None

    def mark_unhealthy(self, error: str) -> None:
        """Mark this backend as unhealthy with an error message."""
        self._healthy = False
        self._last_error = error
        logger.warning("Backend %s marked unhealthy: %s", self.name, error)

    @property
    def is_healthy(self) -> bool:
        """Check if the backend is currently considered healthy."""
        return self._healthy

    @property
    def last_error(self) -> Optional[str]:
        """Return the last error message, if any."""
        return self._last_error

    def record_request(self, success: bool) -> None:
        """Record a request outcome for statistics."""
        self._total_requests += 1
        if not success:
            self._failed_requests += 1

    @property
    def stats(self) -> Dict[str, Any]:
        """Return backend statistics."""
        return {
            "name": self.name,
            "healthy": self._healthy,
            "total_requests": self._total_requests,
            "failed_requests": self._failed_requests,
            "last_error": self._last_error,
        }

    # -- Helper methods for HTTP requests ------------------------------------

    def _http_request(self, url: str, data: Optional[bytes] = None,
                      headers: Optional[Dict[str, str]] = None,
                      method: str = "POST", timeout: Optional[int] = None) -> bytes:
        """Make an HTTP request using urllib.

        Args:
            url: Request URL.
            data: Request body bytes.
            headers: Request headers dict.
            method: HTTP method (GET, POST, etc.).
            timeout: Request timeout in seconds.

        Returns:
            Response body as bytes.

        Raises:
            urllib.error.URLError: On network errors.
            urllib.error.HTTPError: On HTTP errors.
        """
        timeout = timeout or self.timeout
        headers = headers or {}

        req = urllib.request.Request(url, data=data, headers=headers, method=method)

        # Create SSL context that doesn't verify (for compatibility)
        ctx = ssl.create_default_context()
        ctx.check_hostname = False
        ctx.verify_mode = ssl.CERT_NONE

        try:
            with urllib.request.urlopen(req, timeout=timeout, context=ctx) as resp:
                return resp.read()
        except urllib.error.HTTPError as e:
            body = e.read().decode("utf-8", errors="replace")
            logger.error(
                "HTTP %d from %s: %s", e.code, url, body[:500]
            )
            raise

    def _http_request_stream(self, url: str, data: Optional[bytes] = None,
                             headers: Optional[Dict[str, str]] = None,
                             method: str = "POST",
                             timeout: Optional[int] = None) -> Generator[bytes, None, None]:
        """Make a streaming HTTP request, yielding chunks of response data.

        Args:
            url: Request URL.
            data: Request body bytes.
            headers: Request headers dict.
            method: HTTP method.
            timeout: Request timeout in seconds.

        Yields:
            Chunks of response body bytes.
        """
        timeout = timeout or self.timeout
        headers = headers or {}

        req = urllib.request.Request(url, data=data, headers=headers, method=method)

        ctx = ssl.create_default_context()
        ctx.check_hostname = False
        ctx.verify_mode = ssl.CERT_NONE

        try:
            with urllib.request.urlopen(req, timeout=timeout, context=ctx) as resp:
                while True:
                    chunk = resp.read(4096)
                    if not chunk:
                        break
                    yield chunk
        except urllib.error.HTTPError as e:
            body = e.read().decode("utf-8", errors="replace")
            logger.error(
                "HTTP %d from %s (stream): %s", e.code, url, body[:500]
            )
            raise


class BackendError(Exception):
    """Custom exception for backend errors."""

    def __init__(self, message: str, status_code: int = 500, backend_name: str = ""):
        super().__init__(message)
        self.status_code = status_code
        self.backend_name = backend_name
