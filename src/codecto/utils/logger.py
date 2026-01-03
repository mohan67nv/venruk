"""Structured logging for CodeCTO using structlog."""

from __future__ import annotations

import logging
import os
import sys

import structlog


def setup_logging(verbose: bool = False, json_output: bool = False) -> None:
    """
    Configure structured logging for CodeCTO.

    Args:
        verbose: If True, set log level to DEBUG. Otherwise INFO.
        json_output: If True, output logs as JSON (for CI/CD). Otherwise console.
    """
    log_level_str = os.environ.get("CODECTO_LOG_LEVEL", "DEBUG" if verbose else "INFO")
    log_level = getattr(logging, log_level_str.upper(), logging.INFO)

    # Determine output format
    log_format = os.environ.get("CODECTO_LOG_FORMAT", "json" if json_output else "console")

    if log_format == "json":
        renderer = structlog.processors.JSONRenderer()
    else:
        renderer = structlog.dev.ConsoleRenderer(
            colors=sys.stderr.isatty(),
            pad_event=40,
        )

    structlog.configure(
        processors=[
            structlog.contextvars.merge_contextvars,
            structlog.stdlib.filter_by_level,
            structlog.stdlib.add_logger_name,
            structlog.stdlib.add_log_level,
            structlog.processors.TimeStamper(fmt="iso"),
            structlog.processors.StackInfoRenderer(),
            structlog.processors.format_exc_info,
            structlog.processors.UnicodeDecoder(),
            renderer,
        ],
        wrapper_class=structlog.stdlib.BoundLogger,
        context_class=dict,
        logger_factory=structlog.stdlib.LoggerFactory(),
        cache_logger_on_first_use=True,
    )

    # Configure standard logging to route through structlog
    logging.basicConfig(
        format="%(message)s",
        stream=sys.stderr,
        level=log_level,
    )


def get_logger(name: str) -> structlog.stdlib.BoundLogger:
    """
    Get a structured logger instance.

    Args:
        name: Logger name (typically __name__ of the calling module).

    Returns:
        Configured structlog BoundLogger.
    """
    return structlog.get_logger(name)
