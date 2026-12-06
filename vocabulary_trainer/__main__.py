"""Command line entry point: ``python -m vocabulary_trainer``."""

from __future__ import annotations

import argparse
import logging
import sys
from collections.abc import Sequence
from pathlib import Path

from vocabulary_trainer import APP_NAME, __version__, paths
from vocabulary_trainer.config import load_config
from vocabulary_trainer.database import VocabularyRepository
from vocabulary_trainer.logging_config import configure_logging

logger = logging.getLogger(__name__)

SMOKE_TEST_DURATION_MS = 2000


def parse_args(argv: Sequence[str] | None = None) -> argparse.Namespace:
    """Parse the command line arguments. Unknown arguments are logged and ignored."""
    parser = argparse.ArgumentParser(prog="vocabulary-trainer", description=APP_NAME)
    parser.add_argument(
        "--first-run",
        "-first",  # Passed by the installer when the application is launched after setup.
        action="store_true",
        help="show the welcome window",
    )
    parser.add_argument("--debug", action="store_true", help="write debug messages to the log")
    parser.add_argument(
        "--smoke-test",
        action="store_true",
        help=argparse.SUPPRESS,  # Used by the build: open the main window and close it again.
    )
    parser.add_argument("--version", action="version", version=f"%(prog)s {__version__}")
    args, unknown = parser.parse_known_args(argv)
    args.unknown = unknown
    return args


def main(argv: Sequence[str] | None = None) -> int:
    """Start the application and return the exit code."""
    args = parse_args(argv)
    data_dir = paths.data_dir()
    log_file = paths.log_file(data_dir)
    configure_logging(log_file, debug=args.debug)
    logger.info("Starting %s %s (data directory: %s)", APP_NAME, __version__, data_dir)
    if args.unknown:
        logger.warning("Ignoring unknown arguments: %s", " ".join(args.unknown))

    try:
        run(data_dir, log_file, first_run=args.first_run, smoke_test=args.smoke_test)
    except Exception:
        # Windowed builds have no console, so the log file is the only place to find this.
        logger.exception("Unexpected error, the application has to close")
        return 1
    logger.info("Exiting")
    return 0


def run(data_dir: Path, log_file: Path, *, first_run: bool, smoke_test: bool = False) -> None:
    """Open the database and run the user interface until it is closed."""
    config = load_config(paths.config_file(data_dir))
    logger.debug("Configuration: %s", config)

    # Imported here so that --help and --version work without a display.
    from vocabulary_trainer.ui.main_window import MainWindow, create_root  # noqa: PLC0415

    with VocabularyRepository(
        paths.database_file(data_dir),
        legacy_statistics_path=paths.legacy_statistics_file(data_dir),
    ) as repository:
        window = MainWindow(create_root(config.app.theme), config, repository, log_file)
        if first_run:
            window.show_welcome()
        if smoke_test:
            window.root.after(SMOKE_TEST_DURATION_MS, window.root.destroy)
        window.run()


if __name__ == "__main__":
    sys.exit(main())
