"""
Ollama local model backend implementation.

Translates between OpenAI-compatible format and Ollama's native API format.
"""

import json
import logging
import time
import urllib.request
import urllib.error
from typing import Any, Dict, Generator, List, Optional

from .base import BaseBackend, BackendError

logger = logging.getLogger(__name__)

OLLAMA_DEFAULT_URL = "http://localhost:11434"


class OllamaBackend(BaseBackend):
    """Backend for local Ollama models."""

    def __init__(self, config: Dict[str, Any]):
        super().__init__(config)
        if not self.base_url:
            self.base_url = OLLAMA_DEFAULT_URL

    def _build_headers(self) -> Dict[str, str]:
        """Build Ollama request headers."""
        return {"Content-Type": "application/json"}

    @staticmethod
    def _convert_messages_openai_to_ollama(
        messages: List[Dict[str, Any]]
    ) -> str:
        """Convert OpenAI-format messages to Ollama prompt string.

        Ollama's chat endpoint accepts OpenAI-format messages directly,
        so we pass them through. This method is kept for potential
        fallback to the generate endpoint.
        """
        parts = []
        for msg in messages:
            role = msg.get("role", "user")
            content = msg.get("content", "")
            if role == "system":
                parts.append(f"System: {content}")
            elif role == "user":
                parts.append(f"User: {content}")
            elif role == "assistant":
                parts.append(f"Assistant: {content}")
        return "\n".join(parts)

    @staticmethod
    def _convert_response_ollama_to_openai(
        ollama_resp: Dict[str, Any], model: str
    ) -> Dict[str, Any]:
        """Convert Ollama response to OpenAI-compatible format."""
        message = ollama_resp.get("message", {})
        content = message.get("content", "")

        # Ollama reports prompt/completion eval counts
        prompt_tokens = ollama_resp.get("prompt_eval_count", 0) or 0
        completion_tokens = ollama_resp.get("eval_count", 0) or 0

        finish_reason = "stop"
        if ollama_resp.get("done_reason") == "length":
            finish_reason = "length"

        return {
            "id": f"chatcmpl-ollama-{int(time.time())}",
            "object": "chat.completion",
            "created": int(time.time()),
            "model": model,
            "choices": [
                {
                    "index": 0,
                    "message": {
                        "role": "assistant",
                        "content": content,
                    },
                    "finish_reason": finish_reason,
                }
            ],
            "usage": {
                "prompt_tokens": prompt_tokens,
                "completion_tokens": completion_tokens,
                "total_tokens": prompt_tokens + completion_tokens,
            },
        }

    def chat_completion(self, messages: List[Dict[str, Any]],
                        model: str, **kwargs) -> Dict[str, Any]:
        """Send a non-streaming chat completion request to Ollama."""
        url = f"{self.base_url}/api/chat"

        payload: Dict[str, Any] = {
            "model": model,
            "messages": messages,
            "stream": False,
        }
        if "temperature" in kwargs and kwargs["temperature"] is not None:
            payload["options"] = payload.get("options", {})
            payload["options"]["temperature"] = kwargs["temperature"]
        if "max_tokens" in kwargs and kwargs["max_tokens"] is not None:
            payload["options"] = payload.get("options", {})
            payload["options"]["num_predict"] = kwargs["max_tokens"]

        data = json.dumps(payload).encode("utf-8")
        headers = self._build_headers()

        try:
            resp_bytes = self._http_request(url, data=data, headers=headers)
            result = json.loads(resp_bytes.decode("utf-8"))
            self.mark_healthy()
            self.record_request(True)
            return self._convert_response_ollama_to_openai(result, model)
        except urllib.error.HTTPError as e:
            self.record_request(False)
            self.mark_unhealthy(f"HTTP {e.code}")
            try:
                body = json.loads(e.read().decode("utf-8"))
                msg = body.get("error", str(e))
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
        """Send a streaming chat completion request to Ollama."""
        url = f"{self.base_url}/api/chat"

        payload: Dict[str, Any] = {
            "model": model,
            "messages": messages,
            "stream": True,
        }
        if "temperature" in kwargs and kwargs["temperature"] is not None:
            payload["options"] = payload.get("options", {})
            payload["options"]["temperature"] = kwargs["temperature"]
        if "max_tokens" in kwargs and kwargs["max_tokens"] is not None:
            payload["options"] = payload.get("options", {})
            payload["options"]["num_predict"] = kwargs["max_tokens"]

        data = json.dumps(payload).encode("utf-8")
        headers = self._build_headers()

        try:
            msg_id = f"chatcmpl-ollama-{int(time.time())}"
            created = int(time.time())

            buffer = ""
            for chunk in self._http_request_stream(
                url, data=data, headers=headers
            ):
                buffer += chunk.decode("utf-8", errors="replace")

                while "\n" in buffer:
                    line, buffer = buffer.split("\n", 1)
                    line = line.strip()
                    if not line:
                        continue

                    try:
                        event = json.loads(line)
                        converted = self._convert_stream_chunk(
                            event, model, msg_id, created
                        )
                        if converted:
                            yield f"data: {json.dumps(converted)}\n\n"

                        # Ollama signals completion with "done": true
                        if event.get("done", False):
                            yield "data: [DONE]\n\n"
                            self.mark_healthy()
                            self.record_request(True)
                            return
                    except json.JSONDecodeError:
                        pass

            yield "data: [DONE]\n\n"
            self.mark_healthy()
            self.record_request(True)

        except urllib.error.HTTPError as e:
            self.record_request(False)
            self.mark_unhealthy(f"HTTP {e.code}")
            error_data = {
                "error": {
                    "message": f"Ollama backend returned HTTP {e.code}",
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
                    "message": f"Ollama connection error: {e}",
                    "type": "backend_error",
                    "code": 502,
                }
            }
            yield f"data: {json.dumps(error_data)}\n\n"
            yield "data: [DONE]\n\n"

    @staticmethod
    def _convert_stream_chunk(
        chunk: Dict[str, Any], model: str, msg_id: str, created: int
    ) -> Optional[Dict[str, Any]]:
        """Convert an Ollama streaming chunk to OpenAI format."""
        message = chunk.get("message", {})
        content = message.get("content", "")

        if not content and not chunk.get("done", False):
            return None

        finish_reason = None
        if chunk.get("done", False):
            finish_reason = "stop"
            if chunk.get("done_reason") == "length":
                finish_reason = "length"

        return {
            "id": msg_id,
            "object": "chat.completion.chunk",
            "created": created,
            "model": model,
            "choices": [
                {
                    "index": 0,
                    "delta": {"content": content} if content else {},
                    "finish_reason": finish_reason,
                }
            ],
        }

    def list_models(self) -> List[str]:
        """Return configured model names.

        Could also query Ollama's /api/tags endpoint for available models.
        """
        return super().list_models()

    def health_check(self) -> bool:
        """Check Ollama health by querying the tags endpoint."""
        try:
            url = f"{self.base_url}/api/tags"
            resp = self._http_request(url, method="GET", timeout=5)
            if resp:
                self.mark_healthy()
                return True
        except Exception as e:
            self.mark_unhealthy(str(e))
            return False
        return False
