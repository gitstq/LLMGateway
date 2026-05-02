"""
Google Gemini backend implementation.

Translates between OpenAI-compatible format and Gemini's native API format.
"""

import json
import logging
import time
import urllib.request
import urllib.error
from typing import Any, Dict, Generator, List, Optional
from urllib.parse import urlencode

from .base import BaseBackend, BackendError

logger = logging.getLogger(__name__)

GEMINI_BASE_URL = "https://generativelanguage.googleapis.com"


class GeminiBackend(BaseBackend):
    """Backend for Google Gemini API."""

    def __init__(self, config: Dict[str, Any]):
        super().__init__(config)
        if not self.base_url:
            self.base_url = GEMINI_BASE_URL

    def _build_url(self, model: str, stream: bool = False) -> str:
        """Build the Gemini API URL with API key."""
        action = "streamGenerateContent" if stream else "generateContent"
        return f"{self.base_url}/v1beta/models/{model}:{action}?key={self.api_key}"

    @staticmethod
    def _convert_messages_openai_to_gemini(
        messages: List[Dict[str, Any]]
    ) -> tuple:
        """Convert OpenAI-format messages to Gemini format.

        Returns:
            Tuple of (system_instruction, contents_list).
        """
        system_parts = []
        contents = []

        for msg in messages:
            role = msg.get("role", "user")
            content = msg.get("content", "")

            if role == "system":
                system_parts.append(content)
            elif role == "user":
                contents.append({
                    "role": "user",
                    "parts": [{"text": content}],
                })
            elif role == "assistant":
                contents.append({
                    "role": "model",
                    "parts": [{"text": content}],
                })

        system_instruction = None
        if system_parts:
            system_instruction = {"parts": [{"text": "\n".join(system_parts)}]}

        return system_instruction, contents

    @staticmethod
    def _convert_response_gemini_to_openai(
        gemini_resp: Dict[str, Any], model: str
    ) -> Dict[str, Any]:
        """Convert Gemini response to OpenAI-compatible format."""
        candidates = gemini_resp.get("candidates", [])
        text_parts = []
        finish_reason = "stop"

        if candidates:
            candidate = candidates[0]
            content = candidate.get("content", {})
            parts = content.get("parts", [])
            text_parts = [p.get("text", "") for p in parts]

            reason = candidate.get("finishReason", "STOP")
            reason_map = {
                "STOP": "stop",
                "MAX_TOKENS": "length",
                "SAFETY": "content_filter",
                "RECITATION": "content_filter",
            }
            finish_reason = reason_map.get(reason, reason.lower())

        usage = gemini_resp.get("usageMetadata", {})

        return {
            "id": f"chatcmpl-gemini-{int(time.time())}",
            "object": "chat.completion",
            "created": int(time.time()),
            "model": model,
            "choices": [
                {
                    "index": 0,
                    "message": {
                        "role": "assistant",
                        "content": "".join(text_parts),
                    },
                    "finish_reason": finish_reason,
                }
            ],
            "usage": {
                "prompt_tokens": usage.get("promptTokenCount", 0),
                "completion_tokens": usage.get("candidatesTokenCount", 0),
                "total_tokens": usage.get("totalTokenCount", 0),
            },
        }

    def chat_completion(self, messages: List[Dict[str, Any]],
                        model: str, **kwargs) -> Dict[str, Any]:
        """Send a non-streaming chat completion request to Gemini."""
        url = self._build_url(model, stream=False)
        system_instruction, contents = self._convert_messages_openai_to_gemini(messages)

        payload: Dict[str, Any] = {"contents": contents}
        if system_instruction:
            payload["systemInstruction"] = system_instruction

        generation_config = {}
        if "temperature" in kwargs and kwargs["temperature"] is not None:
            generation_config["temperature"] = kwargs["temperature"]
        if "max_tokens" in kwargs and kwargs["max_tokens"] is not None:
            generation_config["maxOutputTokens"] = kwargs["max_tokens"]
        if "top_p" in kwargs and kwargs["top_p"] is not None:
            generation_config["topP"] = kwargs["top_p"]
        if generation_config:
            payload["generationConfig"] = generation_config

        data = json.dumps(payload).encode("utf-8")
        headers = {"Content-Type": "application/json"}

        try:
            resp_bytes = self._http_request(url, data=data, headers=headers)
            result = json.loads(resp_bytes.decode("utf-8"))
            self.mark_healthy()
            self.record_request(True)
            return self._convert_response_gemini_to_openai(result, model)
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
        """Send a streaming chat completion request to Gemini."""
        url = self._build_url(model, stream=True)
        system_instruction, contents = self._convert_messages_openai_to_gemini(messages)

        payload: Dict[str, Any] = {"contents": contents}
        if system_instruction:
            payload["systemInstruction"] = system_instruction

        generation_config = {}
        if "temperature" in kwargs and kwargs["temperature"] is not None:
            generation_config["temperature"] = kwargs["temperature"]
        if "max_tokens" in kwargs and kwargs["max_tokens"] is not None:
            generation_config["maxOutputTokens"] = kwargs["max_tokens"]
        if generation_config:
            payload["generationConfig"] = generation_config

        data = json.dumps(payload).encode("utf-8")
        headers = {"Content-Type": "application/json"}

        try:
            msg_id = f"chatcmpl-gemini-{int(time.time())}"
            created = int(time.time())

            buffer = ""
            for chunk in self._http_request_stream(
                url, data=data, headers=headers
            ):
                buffer += chunk.decode("utf-8", errors="replace")

                # Gemini streaming returns JSON array chunks
                # We need to handle partial JSON carefully
                while "\n" in buffer:
                    line, buffer = buffer.split("\n", 1)
                    line = line.strip()
                    if not line:
                        continue

                    # Try to parse as JSON (Gemini streams JSON objects)
                    try:
                        event = json.loads(line)
                        converted = self._convert_stream_chunk(
                            event, model, msg_id, created
                        )
                        if converted:
                            yield f"data: {json.dumps(converted)}\n\n"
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
                    "message": f"Gemini backend returned HTTP {e.code}",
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
                    "message": f"Gemini connection error: {e}",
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
        """Convert a Gemini streaming chunk to OpenAI format."""
        candidates = chunk.get("candidates", [])
        if not candidates:
            return None

        candidate = candidates[0]
        content = candidate.get("content", {})
        parts = content.get("parts", [])
        text = "".join(p.get("text", "") for p in parts)

        reason = candidate.get("finishReason")
        finish_reason = None
        if reason:
            reason_map = {
                "STOP": "stop",
                "MAX_TOKENS": "length",
                "SAFETY": "content_filter",
            }
            finish_reason = reason_map.get(reason, reason.lower() if reason else None)

        return {
            "id": msg_id,
            "object": "chat.completion.chunk",
            "created": created,
            "model": model,
            "choices": [
                {
                    "index": 0,
                    "delta": {"content": text} if text else {},
                    "finish_reason": finish_reason,
                }
            ],
        }

    def list_models(self) -> List[str]:
        """Return configured model names."""
        return super().list_models()

    def health_check(self) -> bool:
        """Check Gemini API health by querying the models list."""
        try:
            url = f"{self.base_url}/v1beta/models?key={self.api_key}"
            resp = self._http_request(url, method="GET", timeout=10)
            if resp:
                self.mark_healthy()
                return True
        except Exception as e:
            self.mark_unhealthy(str(e))
            return False
        return False
