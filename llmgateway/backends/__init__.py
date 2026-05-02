"""
Backend implementations for LLMGateway.
"""

from .base import BaseBackend
from .openai import OpenAIBackend
from .claude import ClaudeBackend
from .gemini import GeminiBackend
from .ollama import OllamaBackend

# Registry mapping backend type names to classes
BACKEND_REGISTRY = {
    "openai": OpenAIBackend,
    "claude": ClaudeBackend,
    "gemini": GeminiBackend,
    "ollama": OllamaBackend,
}


def create_backend(backend_config: dict) -> BaseBackend:
    """Factory function to create a backend instance from config dict.

    Args:
        backend_config: Configuration dict with 'type', 'name', etc.

    Returns:
        An instance of the appropriate backend class.

    Raises:
        ValueError: If the backend type is unknown.
    """
    backend_type = backend_config.get("type", "").lower()
    cls = BACKEND_REGISTRY.get(backend_type)
    if cls is None:
        raise ValueError(f"Unknown backend type: {backend_type}")
    return cls(backend_config)
