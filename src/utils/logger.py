"""Logging configuration with rich formatting."""

import logging
import sys
from functools import lru_cache

from rich.console import Console
from rich.logging import RichHandler


@lru_cache
def get_logger(name: str = "air_quality") -> logging.Logger:
    """Get a configured logger instance with rich formatting."""
    from src.utils.config import get_settings

    settings = get_settings()

    logger = logging.getLogger(name)

    if logger.handlers:
        return logger

    logger.setLevel(getattr(logging, settings.log_level.upper()))

    if settings.log_format == "rich":
        console = Console(stderr=True)
        handler = RichHandler(
            console=console,
            show_time=True,
            show_path=False,
            markup=True,
            rich_tracebacks=True,
        )
        handler.setFormatter(logging.Formatter("%(message)s"))
    else:
        handler = logging.StreamHandler(sys.stderr)
        handler.setFormatter(
            logging.Formatter(
                "%(asctime)s - %(name)s - %(levelname)s - %(message)s",
                datefmt="%Y-%m-%d %H:%M:%S",
            )
        )

    logger.addHandler(handler)
    logger.propagate = False

    return logger
