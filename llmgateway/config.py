"""
YAML configuration loader and manager for LLMGateway.

Supports loading from YAML files with fallback to a built-in minimal parser
when PyYAML is not installed.
"""

import logging
import os
from typing import Any, Dict, List, Optional

logger = logging.getLogger(__name__)

# Try to import PyYAML; fall back to built-in parser if unavailable
try:
    import yaml

    _HAS_YAML = True
except ImportError:
    _HAS_YAML = False
    logger.info("PyYAML not installed, using built-in YAML parser")


# ---------------------------------------------------------------------------
# Minimal YAML parser for when PyYAML is not available.
# Handles the subset of YAML used in our config files (no anchors, no complex types).
# ---------------------------------------------------------------------------

def _parse_yaml_simple(text: str) -> Any:
    """Parse a simple YAML document (supports mappings, sequences, scalars)."""
    lines = text.split("\n")
    # Filter out empty lines and comments, but keep track of original indices
    parsed, _ = _parse_block(lines, 0, 0)
    return parsed


def _get_indent(line: str) -> int:
    """Return the indentation level of a line."""
    return len(line) - len(line.lstrip())


def _is_blank_or_comment(line: str) -> bool:
    """Check if a line is blank or a comment."""
    stripped = line.strip()
    return not stripped or stripped.startswith("#")


def _parse_block(lines: List[str], start: int, base_indent: int):
    """Parse a block of YAML lines at the given indentation level.

    Returns:
        Tuple of (parsed_value, next_line_index).
    """
    i = start
    # Skip blank/comment lines at the start
    while i < len(lines) and _is_blank_or_comment(lines[i]):
        i += 1

    if i >= len(lines):
        return None, i

    line = lines[i]
    stripped = line.strip()
    indent = _get_indent(line)

    if indent < base_indent:
        return None, i

    # Determine if this is a sequence or mapping
    if stripped.startswith("- "):
        return _parse_sequence(lines, i, indent)
    elif ":" in stripped:
        return _parse_mapping(lines, i, indent)
    else:
        # Bare scalar
        return _parse_scalar(stripped), i + 1


def _parse_sequence(lines: List[str], start: int, base_indent: int):
    """Parse a YAML sequence (list of items starting with '- ')."""
    result = []
    i = start

    while i < len(lines):
        # Skip blank/comment lines
        while i < len(lines) and _is_blank_or_comment(lines[i]):
            i += 1
        if i >= len(lines):
            break

        line = lines[i]
        stripped = line.strip()
        indent = _get_indent(line)

        # Stop if we've dedented past the sequence level
        if indent < base_indent:
            break

        # Only process list items at the exact base indent
        if indent == base_indent and stripped.startswith("- "):
            item_text = stripped[2:].strip()

            if not item_text or item_text.startswith("#"):
                i += 1
                continue

            # Check if this is a simple scalar or has sub-content
            # Look ahead for indented content
            j = i + 1
            sub_lines = []
            while j < len(lines):
                if _is_blank_or_comment(lines[j]):
                    j += 1
                    continue
                sub_indent = _get_indent(lines[j])
                if sub_indent <= base_indent:
                    break
                sub_lines.append(lines[j])
                j += 1

            if sub_lines:
                # Determine the sub-content indent
                sub_base = _get_indent(sub_lines[0])
                # Re-indent sub_lines relative to 0
                normalized = []
                for sl in sub_lines:
                    si = _get_indent(sl)
                    normalized.append(" " * (si - sub_base) + sl.strip())

                if item_text and ":" in item_text:
                    # The item text itself starts a mapping key
                    combined = item_text + "\n" + "\n".join(normalized)
                    parsed, _ = _parse_mapping_from_text(combined, 0)
                    result.append(parsed)
                else:
                    # Sub-content is either a mapping or sequence
                    first_sub = normalized[0].strip()
                    if first_sub.startswith("- "):
                        parsed, _ = _parse_sequence(normalized, 0, 0)
                        result.append(parsed)
                    elif ":" in first_sub:
                        parsed, _ = _parse_mapping(normalized, 0, 0)
                        result.append(parsed)
                    else:
                        result.append(_parse_scalar(item_text))
            else:
                # Simple scalar item
                if ":" in item_text:
                    # Could be a mapping like "name: value"
                    parsed, _ = _parse_mapping_from_text(item_text, 0)
                    result.append(parsed)
                else:
                    result.append(_parse_scalar(item_text))

            i = j
        else:
            # Skip lines that don't match (shouldn't happen in well-formed YAML)
            i += 1

    return result, i


def _parse_mapping_from_text(text: str, base_indent: int):
    """Parse a mapping from a text string."""
    lines = text.split("\n")
    return _parse_mapping(lines, 0, base_indent)


def _parse_mapping(lines: List[str], start: int, base_indent: int):
    """Parse a YAML mapping (key: value pairs)."""
    result = {}
    i = start

    while i < len(lines):
        # Skip blank/comment lines
        while i < len(lines) and _is_blank_or_comment(lines[i]):
            i += 1
        if i >= len(lines):
            break

        line = lines[i]
        stripped = line.strip()
        indent = _get_indent(line)

        # Stop if we've dedented
        if indent < base_indent:
            break

        # Only process mapping entries at the exact base indent
        if indent == base_indent and ":" in stripped:
            colon_pos = stripped.index(":")
            key = stripped[:colon_pos].strip().strip('"').strip("'")
            val_str = stripped[colon_pos + 1:].strip()

            # Remove inline comments from val_str (but not inside quotes)
            if val_str and not val_str.startswith('"') and not val_str.startswith("'"):
                if "#" in val_str:
                    val_str = val_str[:val_str.index("#")].strip()

            if not val_str or val_str.startswith("#"):
                # Value is on subsequent lines
                j = i + 1
                sub_lines = []
                while j < len(lines):
                    if _is_blank_or_comment(lines[j]):
                        j += 1
                        continue
                    sub_indent = _get_indent(lines[j])
                    if sub_indent <= base_indent:
                        break
                    sub_lines.append(lines[j])
                    j += 1

                if sub_lines:
                    sub_base = _get_indent(sub_lines[0])
                    normalized = []
                    for sl in sub_lines:
                        si = _get_indent(sl)
                        normalized.append(" " * (si - sub_base) + sl.strip())

                    first_sub = normalized[0].strip()
                    if first_sub.startswith("- "):
                        parsed, _ = _parse_sequence(normalized, 0, 0)
                        result[key] = parsed
                    elif ":" in first_sub:
                        parsed, _ = _parse_mapping(normalized, 0, 0)
                        result[key] = parsed
                    else:
                        result[key] = _parse_scalar(first_sub)
                else:
                    result[key] = None
                i = j
            else:
                result[key] = _parse_scalar(val_str)
                i += 1
        else:
            i += 1

    return result, i


def _parse_scalar(value: str) -> Any:
    """Parse a YAML scalar value (string, int, float, bool, null)."""
    # Remove inline comments (careful with # inside strings)
    if '"' in value or "'" in value:
        return value.strip('"').strip("'")

    if "#" in value:
        value = value[:value.index("#")].strip()

    value = value.strip()
    if not value:
        return None

    # Boolean
    if value.lower() in ("true", "yes", "on"):
        return True
    if value.lower() in ("false", "no", "off"):
        return False

    # Null
    if value.lower() in ("null", "~", "none"):
        return None

    # Strip quotes
    if (value.startswith('"') and value.endswith('"')) or \
       (value.startswith("'") and value.endswith("'")):
        return value[1:-1]

    # Number
    try:
        return int(value)
    except ValueError:
        pass
    try:
        return float(value)
    except ValueError:
        pass

    return value


# ---------------------------------------------------------------------------
# Configuration class
# ---------------------------------------------------------------------------

DEFAULT_CONFIG = {
    "server": {
        "host": "0.0.0.0",
        "port": 9090,
        "dashboard_port": 9091,
        "log_level": "INFO",
    },
    "backends": [],
    "routing": {
        "strategy": "weighted",
        "fallback": True,
        "health_check_interval": 30,
    },
    "rate_limit": {
        "enabled": True,
        "requests_per_minute": 60,
        "requests_per_hour": 1000,
    },
    "stats": {
        "enabled": True,
        "retention_hours": 24,
    },
}


class Config:
    """Manages gateway configuration loaded from a YAML file."""

    def __init__(self, config_path: Optional[str] = None):
        self._raw: Dict[str, Any] = {}
        self._config_path = config_path
        self.load(config_path)

    def load(self, config_path: Optional[str] = None) -> None:
        """Load configuration from a YAML file, merging with defaults."""
        if config_path:
            self._config_path = config_path

        if self._config_path and os.path.isfile(self._config_path):
            logger.info("Loading configuration from %s", self._config_path)
            with open(self._config_path, "r", encoding="utf-8") as f:
                text = f.read()
            if _HAS_YAML:
                loaded = yaml.safe_load(text) or {}
            else:
                loaded = _parse_yaml_simple(text) or {}
            self._raw = self._deep_merge(DEFAULT_CONFIG, loaded)
        else:
            if self._config_path:
                logger.warning(
                    "Config file %s not found, using defaults", self._config_path
                )
            self._raw = dict(DEFAULT_CONFIG)

        self._validate()

    def _deep_merge(self, base: Dict, override: Dict) -> Dict:
        """Deep merge two dictionaries; *override* takes precedence."""
        result = dict(base)
        for key, value in override.items():
            if key in result and isinstance(result[key], dict) and isinstance(value, dict):
                result[key] = self._deep_merge(result[key], value)
            else:
                result[key] = value
        return result

    def _validate(self) -> None:
        """Basic validation of configuration values."""
        server = self._raw.get("server", {})
        port = server.get("port", 9090)
        if not (1 <= port <= 65535):
            raise ValueError(f"Invalid server port: {port}")

        dash_port = server.get("dashboard_port", 9091)
        if not (1 <= dash_port <= 65535):
            raise ValueError(f"Invalid dashboard port: {dash_port}")

        strategy = self._raw.get("routing", {}).get("strategy", "weighted")
        if strategy not in ("round-robin", "random", "weighted"):
            raise ValueError(f"Unknown routing strategy: {strategy}")

        for backend in self._raw.get("backends", []):
            if "name" not in backend or "type" not in backend:
                raise ValueError("Each backend must have 'name' and 'type' fields")

    # -- Convenience accessors ------------------------------------------------

    @property
    def server_host(self) -> str:
        return self._raw.get("server", {}).get("host", "0.0.0.0")

    @property
    def server_port(self) -> int:
        return self._raw.get("server", {}).get("port", 9090)

    @property
    def dashboard_port(self) -> int:
        return self._raw.get("server", {}).get("dashboard_port", 9091)

    @property
    def log_level(self) -> str:
        return self._raw.get("server", {}).get("log_level", "INFO")

    @property
    def backends(self) -> List[Dict[str, Any]]:
        return self._raw.get("backends", [])

    @property
    def routing_strategy(self) -> str:
        return self._raw.get("routing", {}).get("strategy", "weighted")

    @property
    def routing_fallback(self) -> bool:
        return self._raw.get("routing", {}).get("fallback", True)

    @property
    def health_check_interval(self) -> int:
        return self._raw.get("routing", {}).get("health_check_interval", 30)

    @property
    def rate_limit_enabled(self) -> bool:
        return self._raw.get("rate_limit", {}).get("enabled", True)

    @property
    def requests_per_minute(self) -> int:
        return self._raw.get("rate_limit", {}).get("requests_per_minute", 60)

    @property
    def requests_per_hour(self) -> int:
        return self._raw.get("rate_limit", {}).get("requests_per_hour", 1000)

    @property
    def stats_enabled(self) -> bool:
        return self._raw.get("stats", {}).get("enabled", True)

    @property
    def stats_retention_hours(self) -> int:
        return self._raw.get("stats", {}).get("retention_hours", 24)

    @property
    def raw(self) -> Dict[str, Any]:
        return dict(self._raw)

    def __repr__(self) -> str:
        return f"Config(path={self._config_path!r})"
