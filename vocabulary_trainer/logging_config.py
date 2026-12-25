"""Logging setup of the application."""

from __future__ import annotations

import contextlib
import logging
import sys
from logging.handlers import RotatingFileHandler
from pathlib import Path

LOG_FORMAT = "%(asctime)s %(levelname)-8s %(name)s: %(message)s"
MAX_LOG_BYTES = 1_000_000
LOG_BACKUP_COUNT = 3


def configure_logging(log_file: Path | None, *, debug: bool = False) -> None:
    """Send log messages to a rotating log file and, if available, to the console.

    Parameters
    ----------
    log_file
        The file to write to, or ``None`` to only log to the console.
    debug
        Also record debug messages. By default only info messages and above are kept.
    """
    handlers: list[logging.Handler] = []
    # Windowed builds (PyInstaller --noconsole) have no stderr.
    if sys.stderr is not None:
        handlers.append(logging.StreamHandler())
    if log_file is not None:
        # Logging must never prevent the application from starting.
        with contextlib.suppress(OSError):
            handlers.append(
                RotatingFileHandler(
                    log_file,
                    maxBytes=MAX_LOG_BYTES,
                    backupCount=LOG_BACKUP_COUNT,
                    encoding="utf-8",
                )
            )

    logging.basicConfig(
        level=logging.DEBUG if debug else logging.INFO,
        format=LOG_FORMAT,
        handlers=handlers or [logging.NullHandler()],
        force=True,
    )
    logging.captureWarnings(capture=True)
