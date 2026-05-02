"""
OpenAI-compatible backend implementation.

Supports any API that follows the OpenAI chat completion format,
including OpenAI itself and DeepSeek.
"""

import json
import logging
import time
import urllib.request
import urllib.error
from typing import Any, Dict, Generator, List, Optional

from .base import BaseBackend, BackendError

logger = logging.getLogger(__name__)


class OpenAIBackend(BaseBackend):
    """Backend for OpenAI-compatible APIs (OpenAI, DeepSeek, etc.)."""

    def __init__(self, config: Dict[str, Any]):
        super().__init__(config)
        # Default base URL for OpenAI
        if not self.base_url:
            self.base_url = "https://api.openai.com"

    def _build_headers(self) -> Dict[str, str]:
        """Build request headers with authorization."""
        return {
            "Content-Type": "application/json",
            "Authorization": f"Bearer {self.api_key}",
        }

    def chat_completion(self, messages: List[Dict[str, Any]],
                        model: str, **kwargs) -> Dict[str, Any]:
        """Send a non-streaming chat completion request.

        Args:
            messages: Chat messages in OpenAI format.
            model: Model identifier.
            **kwargs: temperature, max_tokens, etc.

        Returns:
            OpenAI-format response dict.
        """
        url = f"{self.base_url}/v1/chat/completions"
        payload = {
            "model": model,
            "messages": messages,
            "stream": False,
        }
        # Merge optional parameters
        for key in ("temperature", "max_tokens", "top_p", "stop",
                     "presence_penalty", "frequency_penalty"):
            if key in kwargs and kwargs[key] is not None:
                payload[key] = kwargs[key]

        data = json.dumps(payload).encode("utf-8")
        headers = self._build_headers()

        try:
            self.record_request(False)  # Assume failure; mark success later
            resp_bytes = self._http_request(url, data=data, headers=headers)
            result = json.loads(resp_bytes.decode("utf-8"))
            self.record_request(True)
            self.mark_healthy()
            return result
        except urllib.error.HTTPError as e:
            self.record_request(False)
            self.mark_unhealthy(f"HTTP {e.code}")
            try:
                body = json.loads(e.read().decode("utf-8"))
                msg = body.get("error", {}).get("message", str(e))
            except Exception:
                msg = str(e)
            raise BackendError(msg, status_code=e.code, backend_name=self.name)
        except (urllib.error.URLError, OSError) as e:
            self.record_request(False)
            self.mark_unhealthy(str(e))
            raise BackendError(f"Connection error: {e}", status_code=502,
                               backend_name=self.name)

    def stream_chat_completion(self, messages: List[Dict[str, Any]],
                               model: str, **kwargs) -> Generator[str, None, None]:
        """Send a streaming chat completion request.

        Yields:
            SSE-formatted strings ("data: {...}\\n\\n").
        """
        url = f"{self.base_url}/v1/chat/completions"
        payload = {
            "model": model,
            "messages": messages,
            "stream": True,
        }
        for key in ("temperature", "max_tokens", "top_p", "stop",
                     "presence_penalty", "frequency_penalty"):
            if key in kwargs and kwargs[key] is not None:
                payload[key] = kwargs[key]

        data = json.dumps(payload).encode("utf-8")
        headers = self._build_headers()

        try:
            buffer = ""
            for chunk in self._http_request_stream(
                url, data=data, headers=headers
            ):
                buffer += chunk.decode("utf-8", errors="replace")
                # Process complete SSE lines from the buffer
                while "\n" in buffer:
                    line, buffer = buffer.split("\n", 1)
                    line = line.strip()
                    if line.startswith("data: "):
                        data_str = line[6:]
                        if data_str.strip() == "[DONE]":
                            yield "data: [DONE]\n\n"
                            self.mark_healthy()
                            self.record_request(True)
                            return
                        # Validate JSON before forwarding
                        try:
                            json.loads(data_str)
                            yield f"data: {data_str}\n\n"
                        except json.JSONDecodeError:
                            logger.warning("Invalid SSE JSON from %s: %s",
                                           self.name, data_str[:200])
                    elif line and not line.startswith(":"):
                        # Forward non-data SSE lines (event:, id:, etc.)
                        yield f"{line}\n\n"

            # If we exit the loop without [DONE], send it
            yield "data: [DONE]\n\n"
            self.mark_healthy()
            self.record_request(True)

        except urllib.error.HTTPError as e:
            self.record_request(False)
            self.mark_unhealthy(f"HTTP {e.code}")
            error_data = {
                "error": {
                    "message": f"Backend {self.name} returned HTTP {e.code}",
                    "type": "backend_error",
                    "code": e.code,
                }
            }
            yield f"data: {json.dumps(error_data)}\n\n"
            yield "data: [DONE]\n\n"
        except (urllib.error.URLError, OSError) as e:
            self.record_request(False)
            self.mark_unhealthy(str(e))
            error_data = {
                "error": {
                    "message": f"Backend {self.name} connection error: {e}",
                    "type": "backend_error",
                    "code": 502,
                }
            }
            yield f"data: {json.dumps(error_data)}\n\n"
            yield "data: [DONE]\n\n"

    def list_models(self) -> List[str]:
        """Return configured model names.

        Could also query the /v1/models endpoint, but configured list
        is more reliable and avoids extra API calls.
        """
        return super().list_models()

    def health_check(self) -> bool:
        """Check backend health by querying the models endpoint."""
        try:
            url = f"{self.base_url}/v1/models"
            headers = self._build_headers()
            resp = self._http_request(url, headers=headers, method="GET",
                                      timeout=10)
            if resp:
                self.mark_healthy()
                return True
        except Exception as e:
            self.mark_unhealthy(str(e))
            return False
        return False
