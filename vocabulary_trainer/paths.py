"""Locations of the user data and bundled assets."""

from __future__ import annotations

import os
import sys
from pathlib import Path

from platformdirs import user_data_path

DATA_DIR_ENV_VAR = "VOCABULARY_TRAINER_DATA_DIR"
"""Environment variable that overrides the data directory, e.g. for a portable setup."""

# Kept for compatibility with version 1.x, which stored its data in %LOCALAPPDATA%\tobfd.
_DATA_DIR_NAME = "tobfd"

PROJECT_ROOT = Path(__file__).resolve().parent.parent


def data_dir() -> Path:
    r"""Return the directory for the database, configuration and logs, creating it if needed.

    On Windows this is ``%LOCALAPPDATA%\tobfd``. It can be overridden with the
    ``VOCABULARY_TRAINER_DATA_DIR`` environment variable.
    """
    override = os.environ.get(DATA_DIR_ENV_VAR)
    directory = Path(override) if override else user_data_path(_DATA_DIR_NAME, appauthor=False)
    directory.mkdir(parents=True, exist_ok=True)
    return directory


def database_file(directory: Path) -> Path:
    """Return the path of the database inside the data directory."""
    return directory / "vocabulary.db"


def legacy_statistics_file(directory: Path) -> Path:
    """Return the path of the separate statistics database used by version 1.x."""
    return directory / "statistics.db"


def config_file(directory: Path) -> Path:
    """Return the path of the configuration file inside the data directory."""
    return directory / "config.yaml"


def log_file(directory: Path) -> Path:
    """Return the path of the log file inside the data directory."""
    return directory / "vocabulary_trainer.log"


def find_asset(name: str) -> Path | None:
    """Return the path of an image from the ``img`` folder, or ``None`` if it is missing.

    Works when running from source as well as in a PyInstaller build, where the folder
    is either bundled or installed next to the executable.
    """
    candidates = [PROJECT_ROOT / "img" / name]
    if getattr(sys, "frozen", False):
        candidates.insert(0, Path(sys.executable).resolve().parent / "img" / name)
        bundle_dir = getattr(sys, "_MEIPASS", None)
        if bundle_dir is not None:
            candidates.insert(0, Path(bundle_dir) / "img" / name)
    return next((path for path in candidates if path.is_file()), None)
