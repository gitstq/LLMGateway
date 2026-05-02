"""
Claude (Anthropic) backend implementation.

Translates between OpenAI-compatible format and Claude's native API format.
"""

import json
import logging
import time
import urllib.request
import urllib.error
from typing import Any, Dict, Generator, List, Optional

from .base import BaseBackend, BackendError

logger = logging.getLogger(__name__)

# Claude API base URL
CLAUDE_BASE_URL = "https://api.anthropic.com"
CLAUDE_API_VERSION = "2023-06-01"


class ClaudeBackend(BaseBackend):
    """Backend for Anthropic Claude API."""

    def __init__(self, config: Dict[str, Any]):
        super().__init__(config)
        if not self.base_url:
            self.base_url = CLAUDE_BASE_URL

    def _build_headers(self) -> Dict[str, str]:
        """Build Claude API request headers."""
        return {
            "Content-Type": "application/json",
            "x-api-key": self.api_key,
            "anthropic-version": CLAUDE_API_VERSION,
        }

    @staticmethod
    def _convert_messages_openai_to_claude(
        messages: List[Dict[str, Any]]
    ) -> tuple:
        """Convert OpenAI-format messages to Claude format.

        Claude expects:
            - A single 'system' string (extracted from system messages)
            - A list of {'role': 'user'|'assistant', 'content': str}

        Returns:
            Tuple of (system_prompt, messages_list).
        """
        system_parts = []
        claude_messages = []

        for msg in messages:
            role = msg.get("role", "user")
            content = msg.get("content", "")

            if role == "system":
                system_parts.append(content)
            elif role in ("user", "assistant"):
                claude_messages.append({"role": role, "content": content})
            else:
                # Treat other roles as user
                claude_messages.append({"role": "user", "content": content})

        system = "\n".join(system_parts) if system_parts else ""
        return system, claude_messages

    @staticmethod
    def _convert_response_claude_to_openai(
        claude_resp: Dict[str, Any], model: str
    ) -> Dict[str, Any]:
        """Convert Claude response to OpenAI-compatible format."""
        content = claude_resp.get("content", [])
        text_parts = [p.get("text", "") for p in content if p.get("type") == "text"]
        combined_text = "".join(text_parts)

        usage = claude_resp.get("usage", {})

        return {
            "id": f"chatcmpl-{claude_resp.get('id', 'unknown')}",
            "object": "chat.completion",
            "created": int(time.time()),
            "model": model,
            "choices": [
                {
                    "index": 0,
                    "message": {
                        "role": "assistant",
                        "content": combined_text,
                    },
                    "finish_reason": claude_resp.get("stop_reason", "stop"),
                }
            ],
            "usage": {
                "prompt_tokens": usage.get("input_tokens", 0),
                "completion_tokens": usage.get("output_tokens", 0),
                "total_tokens": usage.get("input_tokens", 0) + usage.get("output_tokens", 0),
            },
        }

    def chat_completion(self, messages: List[Dict[str, Any]],
                        model: str, **kwargs) -> Dict[str, Any]:
        """Send a non-streaming chat completion request to Claude."""
        url = f"{self.base_url}/v1/messages"
        system, claude_messages = self._convert_messages_openai_to_claude(messages)

        payload: Dict[str, Any] = {
            "model": model,
            "messages": claude_messages,
            "max_tokens": kwargs.get("max_tokens", 4096),
        }
        if system:
            payload["system"] = system
        if "temperature" in kwargs and kwargs["temperature"] is not None:
            payload["temperature"] = kwargs["temperature"]
        if "top_p" in kwargs and kwargs["top_p"] is not None:
            payload["top_p"] = kwargs["top_p"]

        data = json.dumps(payload).encode("utf-8")
        headers = self._build_headers()

        try:
            resp_bytes = self._http_request(url, data=data, headers=headers)
            result = json.loads(resp_bytes.decode("utf-8"))
            self.mark_healthy()
            self.record_request(True)
            return self._convert_response_claude_to_openai(result, model)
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
        """Send a streaming chat completion request to Claude."""
        url = f"{self.base_url}/v1/messages"
        system, claude_messages = self._convert_messages_openai_to_claude(messages)

        payload: Dict[str, Any] = {
            "model": model,
            "messages": claude_messages,
            "max_tokens": kwargs.get("max_tokens", 4096),
            "stream": True,
        }
        if system:
            payload["system"] = system
        if "temperature" in kwargs and kwargs["temperature"] is not None:
            payload["temperature"] = kwargs["temperature"]

        data = json.dumps(payload).encode("utf-8")
        headers = self._build_headers()

        try:
            buffer = ""
            msg_id = f"chatcmpl-claude-{int(time.time())}"
            created = int(time.time())

            for chunk in self._http_request_stream(
                url, data=data, headers=headers
            ):
                buffer += chunk.decode("utf-8", errors="replace")
                while "\n" in buffer:
                    line, buffer = buffer.split("\n", 1)
                    line = line.strip()
                    if not line or line.startswith(":"):
                        continue
                    if line.startswith("data: "):
                        data_str = line[6:]
                        if data_str.strip() == "[DONE]":
                            yield "data: [DONE]\n\n"
                            self.mark_healthy()
                            self.record_request(True)
                            return
                        try:
                            event = json.loads(data_str)
                            converted = self._convert_stream_event(
                                event, model, msg_id, created
                            )
                            if converted:
                                yield f"data: {json.dumps(converted)}\n\n"
                        except json.JSONDecodeError:
                            logger.warning("Invalid SSE JSON from Claude: %s",
                                           data_str[:200])

            yield "data: [DONE]\n\n"
            self.mark_healthy()
            self.record_request(True)

        except urllib.error.HTTPError as e:
            self.record_request(False)
            self.mark_unhealthy(f"HTTP {e.code}")
            error_data = {
                "error": {
                    "message": f"Claude backend returned HTTP {e.code}",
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
                    "message": f"Claude connection error: {e}",
                    "type": "backend_error",
                    "code": 502,
                }
            }
            yield f"data: {json.dumps(error_data)}\n\n"
            yield "data: [DONE]\n\n"

    @staticmethod
    def _convert_stream_event(
        event: Dict[str, Any], model: str, msg_id: str, created: int
    ) -> Optional[Dict[str, Any]]:
        """Convert a Claude streaming event to OpenAI format."""
        event_type = event.get("type", "")

        if event_type == "content_block_delta":
            delta = event.get("delta", {})
            text = delta.get("text", "")
            return {
                "id": msg_id,
                "object": "chat.completion.chunk",
                "created": created,
                "model": model,
                "choices": [
                    {
                        "index": 0,
                        "delta": {"content": text},
                        "finish_reason": None,
                    }
                ],
            }
        elif event_type == "message_stop":
            return {
                "id": msg_id,
                "object": "chat.completion.chunk",
                "created": created,
                "model": model,
                "choices": [
                    {
                        "index": 0,
                        "delta": {},
                        "finish_reason": "stop",
                    }
                ],
            }
        elif event_type == "message_start":
            # Initial message with usage info
            msg = event.get("message", {})
            usage = msg.get("usage", {})
            return {
                "id": msg_id,
                "object": "chat.completion.chunk",
                "created": created,
                "model": model,
                "choices": [
                    {
                        "index": 0,
                        "delta": {"role": "assistant", "content": ""},
                        "finish_reason": None,
                    }
                ],
                "usage": {
                    "prompt_tokens": usage.get("input_tokens", 0),
                    "completion_tokens": 0,
                    "total_tokens": usage.get("input_tokens", 0),
                },
            }

        return None

    def list_models(self) -> List[str]:
        """Return configured model names."""
        return super().list_models()

    def health_check(self) -> False:
        """Claude doesn't have a lightweight health check endpoint.

        We consider it healthy if it hasn't been explicitly marked unhealthy.
        """
        return self.is_healthy
