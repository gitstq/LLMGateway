"""
CLI entry point for LLMGateway.

Usage:
    python -m llmgateway                    # Start with default config.yaml
    python -m llmgateway --config my.yaml   # Start with custom config
    python -m llmgateway --version          # Show version
"""

import argparse
import logging
import sys

from . import __version__
from .config import Config
from .utils import setup_logging

logger = logging.getLogger(__name__)


def parse_args() -> argparse.Namespace:
    """Parse command-line arguments."""
    parser = argparse.ArgumentParser(
        prog="llmgateway",
        description="Lightweight Multi-Backend LLM Unified API Gateway",
    )
    parser.add_argument(
        "--config", "-c",
        default="config.yaml",
        help="Path to configuration file (default: config.yaml)",
    )
    parser.add_argument(
        "--version", "-v",
        action="version",
        version=f"LLMGateway {__version__}",
    )
    return parser.parse_args()


def main() -> None:
    """Main entry point: parse args, load config, start gateway."""
    args = parse_args()

    # Load configuration
    try:
        config = Config(args.config)
    except Exception as e:
        print(f"Error loading configuration: {e}", file=sys.stderr)
        sys.exit(1)

    # Setup logging
    setup_logging(config.log_level)
    logger.info("LLMGateway v%s starting...", __version__)
    logger.info("Configuration loaded from %s", args.config)

    # Import here to avoid circular imports and to allow logging setup first
    from .gateway import GatewayServer
    from .dashboard import DashboardServer

    try:
        # Start main gateway server (blocks)
        gateway = GatewayServer(config)

        # Set dashboard context with gateway components
        from .dashboard import set_dashboard_context
        set_dashboard_context(
            stats=gateway.stats,
            router=gateway.router,
            rate_limiter=gateway.rate_limiter,
            config=config,
        )

        # Start dashboard server in a daemon thread
        dashboard = DashboardServer(config)
        dashboard.start()

        gateway.start()
    except KeyboardInterrupt:
        logger.info("Shutting down...")
    except Exception as e:
        logger.error("Fatal error: %s", e, exc_info=True)
        sys.exit(1)


if __name__ == "__main__":
    main()
