"""The main window of the application."""

from __future__ import annotations

import logging
import tkinter as tk
from pathlib import Path
from tkinter import messagebox
from types import TracebackType

import ttkbootstrap as ttk

from vocabulary_trainer import APP_NAME
from vocabulary_trainer.config import DEFAULT_THEME, Config
from vocabulary_trainer.database import VocabularyRepository
from vocabulary_trainer.paths import find_asset
from vocabulary_trainer.session import LearningMode, LearningSession
from vocabulary_trainer.ui.common import BUTTON_WIDTH, PADDING, add_title, show_centered
from vocabulary_trainer.ui.info_windows import show_statistics_window, show_welcome_window
from vocabulary_trainer.ui.learn_window import LearnWindow
from vocabulary_trainer.ui.vocabulary_window import VocabularyWindow

logger = logging.getLogger(__name__)

ICON_NAME = "logo.png"


def create_root(theme: str) -> ttk.App:
    """Create the application root window with the given color theme.

    ttkbootstrap supports exactly one root window per process, so this is called once
    and the result is shared by every window of the application.
    """
    icon = find_asset(ICON_NAME)
    if icon is None:
        logger.warning("Application icon %s not found", ICON_NAME)
    root = ttk.App(title=APP_NAME, theme=DEFAULT_THEME, iconphoto=str(icon) if icon else "")
    root.withdraw()  # Shown by MainWindow once its content is in place.
    apply_theme(theme)
    return root


def apply_theme(theme: str) -> None:
    """Switch to ``theme``, or keep the current theme if it does not exist."""
    try:
        ttk.Style().theme_use(theme)
    except tk.TclError:
        logger.warning("Unknown theme %r, using %r instead", theme, DEFAULT_THEME)
        ttk.Style().theme_use(DEFAULT_THEME)


class MainWindow:
    """Fills the root window with the main menu and opens the other windows from it.

    Parameters
    ----------
    root
        The application root window, see :func:`create_root`.
    config
        The user configuration.
    repository
        Where vocabularies and statistics are stored.
    log_file
        Shown to the user when an unexpected error occurs.
    """

    def __init__(
        self,
        root: ttk.App,
        config: Config,
        repository: VocabularyRepository,
        log_file: Path | None = None,
    ) -> None:
        self.root = root
        self._config = config
        self._repository = repository
        self._log_file = log_file

        root.report_callback_exception = self._report_exception
        root.resizable(
            width=config.app.can_resize_main_window, height=config.app.can_resize_main_window
        )

        self.frame = ttk.Frame(root)
        self.frame.pack(fill="both", expand=True)
        add_title(self.frame, APP_NAME)
        buttons = ttk.Frame(self.frame, padding=(PADDING * 2, 0, PADDING * 2, PADDING))
        buttons.pack(fill="both", expand=True)
        actions = (
            ("Learn", self.learn_all, "primary"),
            ("Learn wrong vocabularies", self.learn_wrong, "primary"),
            ("Vocabularies", self.open_vocabularies, "info"),
            ("Statistics", self.open_statistics, "info"),
            ("Exit", root.destroy, "secondary"),
        )
        for text, command, style in actions:
            ttk.Button(
                buttons, text=text, command=command, bootstyle=style, width=BUTTON_WIDTH
            ).pack(fill="x", pady=8)

        root.bind("<Return>", lambda _event: self.learn_all())
        show_centered(root, modal=False)

    def run(self) -> None:
        """Run the event loop until the main window is closed."""
        logger.debug("Starting main loop")
        self.root.mainloop()

    def show_welcome(self) -> None:
        """Show the welcome message that is displayed after the installation."""
        show_welcome_window(self.root)

    def learn_all(self) -> LearnWindow | None:
        """Start a learning session with all vocabularies."""
        return self._learn(LearningMode.ALL)

    def learn_wrong(self) -> LearnWindow | None:
        """Start a learning session with the vocabularies that were answered wrong."""
        return self._learn(LearningMode.WRONG)

    def open_vocabularies(self) -> VocabularyWindow:
        """Open the window to manage vocabularies."""
        return VocabularyWindow(
            self.root, self._repository, self._config.app.max_vocab_list_display
        )

    def open_statistics(self) -> None:
        """Open the statistics window."""
        show_statistics_window(self.root, self._repository.get_statistics())

    def _learn(self, mode: LearningMode) -> LearnWindow | None:
        session = LearningSession(self._repository, mode, self._config.learning)
        logger.debug("Starting %s session with %d vocabularies", mode.name, session.total)
        if session.is_finished:
            message = (
                "You don't have any wrong vocabularies. Well done!"
                if mode is LearningMode.WRONG
                else "You haven't added any vocabularies yet.\n"
                "Add some in the “Vocabularies” window first."
            )
            messagebox.showinfo("No vocabularies", message, parent=self.root)
            return None
        return LearnWindow(self.root, session, self._config.learning)

    def _report_exception(
        self,
        exc_type: type[BaseException],
        exc_value: BaseException,
        traceback: TracebackType | None,
    ) -> None:
        """Log errors raised in event handlers and tell the user instead of failing silently."""
        logger.error("Unexpected error", exc_info=(exc_type, exc_value, traceback))
        details = f"\n\nDetails were written to:\n{self._log_file}" if self._log_file else ""
        messagebox.showerror(
            "Unexpected error", f"Something went wrong: {exc_value}{details}", parent=self.root
        )
