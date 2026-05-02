"""
Utility functions for LLMGateway.
"""

import json
import logging
import time
import hashlib
import threading
from typing import Any, Dict, Optional


logger = logging.getLogger(__name__)


def setup_logging(level: str = "INFO") -> None:
    """Configure root logger with consistent formatting."""
    levels = {
        "DEBUG": logging.DEBUG,
        "INFO": logging.INFO,
        "WARNING": logging.WARNING,
        "ERROR": logging.ERROR,
    }
    log_level = levels.get(level.upper(), logging.INFO)
    logging.basicConfig(
        level=log_level,
        format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
        datefmt="%Y-%m-%d %H:%M:%S",
    )


def generate_request_id() -> str:
    """Generate a unique request ID based on timestamp and random bytes."""
    raw = f"{time.time()}-{id(threading.current_thread())}"
    return hashlib.md5(raw.encode()).hexdigest()[:16]


def safe_json_loads(data: bytes) -> Optional[Dict[str, Any]]:
    """Safely parse JSON bytes, returning None on failure."""
    try:
        return json.loads(data.decode("utf-8"))
    except (json.JSONDecodeError, UnicodeDecodeError, ValueError) as e:
        logger.warning("Failed to parse JSON: %s", e)
        return None


def format_elapsed(seconds: float) -> str:
    """Format elapsed time in a human-readable way."""
    if seconds < 1:
        return f"{seconds * 1000:.0f}ms"
    return f"{seconds:.2f}s"


def mask_api_key(key: str) -> str:
    """Mask API key for safe logging, showing only first 8 and last 4 chars."""
    if not key or len(key) < 12:
        return "***"
    return f"{key[:8]}...{key[-4:]}"


def parse_sse_line(line: str) -> Optional[Dict[str, str]]:
    """Parse a single SSE (Server-Sent Events) line.

    Returns a dict with 'event' and 'data' keys, or None for comments/empty lines.
    """
    line = line.strip()
    if not line or line.startswith(":"):
        return None
    if line.startswith("event:"):
        return {"event": line[6:].strip(), "data": ""}
    if line.startswith("data:"):
        return {"event": "", "data": line[5:].strip()}
    return None


def build_error_response(message: str, error_type: str = "invalid_request_error",
                         status_code: int = 400) -> Dict[str, Any]:
    """Build an OpenAI-compatible error response."""
    return {
        "error": {
            "message": message,
            "type": error_type,
            "code": status_code,
        }
    }


def timestamp_now() -> float:
    """Return current UTC timestamp as float."""
    return time.time()
