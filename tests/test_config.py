"""
Tests for configuration loading and management.
"""

import os
import sys
import tempfile
import unittest

# Add parent directory to path for imports
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from llmgateway.config import Config, _parse_yaml_simple


class TestYAMLParser(unittest.TestCase):
    """Tests for the built-in YAML parser."""

    def test_parse_simple_mapping(self):
        """Test parsing a simple key-value mapping."""
        yaml_text = "key: value\nanother: 42"
        result = _parse_yaml_simple(yaml_text)
        self.assertEqual(result["key"], "value")
        self.assertEqual(result["another"], 42)

    def test_parse_nested_mapping(self):
        """Test parsing nested mappings."""
        yaml_text = """
server:
  host: "0.0.0.0"
  port: 9090
"""
        result = _parse_yaml_simple(yaml_text)
        self.assertEqual(result["server"]["host"], "0.0.0.0")
        self.assertEqual(result["server"]["port"], 9090)

    def test_parse_sequence(self):
        """Test parsing a sequence (list)."""
        yaml_text = """
models:
  - gpt-4
  - gpt-3.5-turbo
"""
        result = _parse_yaml_simple(yaml_text)
        self.assertEqual(result["models"], ["gpt-4", "gpt-3.5-turbo"])

    def test_parse_sequence_of_mappings(self):
        """Test parsing a sequence of mappings."""
        yaml_text = """
backends:
  - name: "test"
    type: "openai"
    weight: 5
  - name: "other"
    type: "claude"
    weight: 3
"""
        result = _parse_yaml_simple(yaml_text)
        self.assertEqual(len(result["backends"]), 2)
        self.assertEqual(result["backends"][0]["name"], "test")
        self.assertEqual(result["backends"][1]["type"], "claude")

    def test_parse_boolean(self):
        """Test parsing boolean values."""
        yaml_text = "enabled: true\ndisabled: false"
        result = _parse_yaml_simple(yaml_text)
        self.assertTrue(result["enabled"])
        self.assertFalse(result["disabled"])

    def test_parse_null(self):
        """Test parsing null values."""
        yaml_text = "value: null"
        result = _parse_yaml_simple(yaml_text)
        self.assertIsNone(result["value"])

    def test_parse_comments(self):
        """Test that comments are ignored."""
        yaml_text = "# This is a comment\nkey: value # inline comment"
        result = _parse_yaml_simple(yaml_text)
        self.assertEqual(result["key"], "value")

    def test_parse_quoted_strings(self):
        """Test parsing quoted strings."""
        yaml_text = 'name: "hello world"'
        result = _parse_yaml_simple(yaml_text)
        self.assertEqual(result["name"], "hello world")


class TestConfig(unittest.TestCase):
    """Tests for the Config class."""

    def test_default_config(self):
        """Test loading with no config file uses defaults."""
        config = Config(None)
        self.assertEqual(config.server_host, "0.0.0.0")
        self.assertEqual(config.server_port, 9090)
        self.assertEqual(config.dashboard_port, 9091)
        self.assertEqual(config.routing_strategy, "weighted")
        self.assertTrue(config.routing_fallback)

    def test_load_from_file(self):
        """Test loading configuration from a YAML file."""
        yaml_content = """
server:
  host: "127.0.0.1"
  port: 8080
  dashboard_port: 8081

backends:
  - name: "test-backend"
    type: "openai"
    api_key: "sk-test"
    models: ["gpt-4"]
    weight: 10

routing:
  strategy: "round-robin"
  fallback: false

rate_limit:
  enabled: false

stats:
  enabled: true
"""
        with tempfile.NamedTemporaryFile(
            mode="w", suffix=".yaml", delete=False
        ) as f:
            f.write(yaml_content)
            f.flush()
            config = Config(f.name)

        self.assertEqual(config.server_host, "127.0.0.1")
        self.assertEqual(config.server_port, 8080)
        self.assertEqual(config.dashboard_port, 8081)
        self.assertEqual(config.routing_strategy, "round-robin")
        self.assertFalse(config.routing_fallback)
        self.assertFalse(config.rate_limit_enabled)
        self.assertTrue(config.stats_enabled)
        self.assertEqual(len(config.backends), 1)
        self.assertEqual(config.backends[0]["name"], "test-backend")

        os.unlink(f.name)

    def test_invalid_port(self):
        """Test that invalid port raises ValueError."""
        yaml_content = "server:\n  port: 99999"
        with tempfile.NamedTemporaryFile(
            mode="w", suffix=".yaml", delete=False
        ) as f:
            f.write(yaml_content)
            f.flush()
            with self.assertRaises(ValueError):
                Config(f.name)
        os.unlink(f.name)

    def test_invalid_strategy(self):
        """Test that unknown routing strategy raises ValueError."""
        yaml_content = "routing:\n  strategy: 'invalid-strategy'"
        with tempfile.NamedTemporaryFile(
            mode="w", suffix=".yaml", delete=False
        ) as f:
            f.write(yaml_content)
            f.flush()
            with self.assertRaises(ValueError):
                Config(f.name)
        os.unlink(f.name)

    def test_deep_merge(self):
        """Test that user config overrides defaults but keeps unset values."""
        yaml_content = "server:\n  port: 3000"
        with tempfile.NamedTemporaryFile(
            mode="w", suffix=".yaml", delete=False
        ) as f:
            f.write(yaml_content)
            f.flush()
            config = Config(f.name)

        # Port should be overridden
        self.assertEqual(config.server_port, 3000)
        # Other defaults should remain
        self.assertEqual(config.server_host, "0.0.0.0")
        self.assertEqual(config.dashboard_port, 9091)

        os.unlink(f.name)

    def test_backend_missing_fields(self):
        """Test that backend without name/type raises ValueError."""
        yaml_content = """
backends:
  - weight: 5
"""
        with tempfile.NamedTemporaryFile(
            mode="w", suffix=".yaml", delete=False
        ) as f:
            f.write(yaml_content)
            f.flush()
            with self.assertRaises(ValueError):
                Config(f.name)
        os.unlink(f.name)


if __name__ == "__main__":
    unittest.main()
