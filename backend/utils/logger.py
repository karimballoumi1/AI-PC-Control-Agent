"""
Structured Logging — Configures structlog for JSON-formatted,
queryable log output with file and console handlers.
"""

import sys
import logging
from pathlib import Path

import structlog

from backend.config import LOG_DIR, LOG_LEVEL


def setup_logging():
    """Configure structured logging for the entire application."""

    # Ensure log directory exists
    LOG_DIR.mkdir(parents=True, exist_ok=True)

    # Configure structlog processors
    processors = [
        structlog.contextvars.merge_contextvars,
        structlog.processors.add_log_level,
        structlog.processors.StackInfoRenderer(),
        structlog.dev.set_exc_info,
        structlog.processors.TimeStamper(fmt="iso"),
    ]

    # Console: colorized dev output
    console_processor = structlog.dev.ConsoleRenderer(colors=True)

    # File: JSON output
    file_processor = structlog.processors.JSONRenderer()

    # Setup file handler
    file_handler = logging.FileHandler(
        str(LOG_DIR / "agent.log"),
        encoding="utf-8",
    )
    file_handler.setLevel(getattr(logging, LOG_LEVEL, logging.INFO))

    # Setup console handler
    console_handler = logging.StreamHandler(sys.stdout)
    console_handler.setLevel(getattr(logging, LOG_LEVEL, logging.INFO))

    # Configure root logger
    root_logger = logging.getLogger()
    root_logger.setLevel(getattr(logging, LOG_LEVEL, logging.INFO))
    root_logger.addHandler(file_handler)
    root_logger.addHandler(console_handler)

    # Configure structlog
    structlog.configure(
        processors=processors + [
            structlog.stdlib.ProcessorFormatter.wrap_for_formatter,
        ],
        logger_factory=structlog.stdlib.LoggerFactory(),
        wrapper_class=structlog.stdlib.BoundLogger,
        cache_logger_on_first_use=True,
    )

    # Setup formatter for stdlib handlers
    formatter = structlog.stdlib.ProcessorFormatter(
        processors=[
            structlog.stdlib.ProcessorFormatter.remove_processors_meta,
            structlog.processors.JSONRenderer(),
        ],
    )
    file_handler.setFormatter(formatter)

    console_formatter = structlog.stdlib.ProcessorFormatter(
        processors=[
            structlog.stdlib.ProcessorFormatter.remove_processors_meta,
            structlog.dev.ConsoleRenderer(colors=True),
        ],
    )
    console_handler.setFormatter(console_formatter)

    structlog.get_logger().info("logging_configured", level=LOG_LEVEL)
