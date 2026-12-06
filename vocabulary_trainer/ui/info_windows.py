"""Small informational windows: statistics and welcome message."""

from __future__ import annotations

import tkinter as tk

import ttkbootstrap as ttk

from vocabulary_trainer.models import Statistic
from vocabulary_trainer.ui.common import PADDING, TEXT_FONT, add_title, create_dialog, show_centered

REPOSITORY_URL = "https://github.com/tobfd/vocabulary_trainer"


def accuracy(statistics: dict[Statistic, int]) -> float | None:
    """Return the share of correct answers in percent, or ``None`` without any answers."""
    correct = statistics[Statistic.CORRECT_ANSWERS]
    total = correct + statistics[Statistic.WRONG_ANSWERS]
    return None if total == 0 else 100 * correct / total


def show_statistics_window(parent: tk.Misc, statistics: dict[Statistic, int]) -> ttk.Toplevel:
    """Show the lifetime statistics."""
    window = create_dialog(parent, "Statistics")
    add_title(window, "Statistics")

    table = ttk.Frame(window, padding=(PADDING, 0, PADDING, 10))
    table.pack()
    rows = [(statistic.label, str(statistics[statistic])) for statistic in Statistic]
    share = accuracy(statistics)
    rows.append(("Accuracy", "n/a" if share is None else f"{share:.0f} %"))
    for row, (label, value) in enumerate(rows):
        ttk.Label(table, text=f"{label}:", font=TEXT_FONT).grid(
            row=row, column=0, sticky="w", pady=4
        )
        ttk.Label(table, text=value, font=(*TEXT_FONT, "bold")).grid(
            row=row, column=1, sticky="e", padx=(PADDING, 0), pady=4
        )

    _add_close_button(window)
    show_centered(window)
    return window


def show_welcome_window(parent: tk.Misc) -> ttk.Toplevel:
    """Greet the user after the installation."""
    window = create_dialog(parent, "Welcome")
    add_title(window, "Welcome to the Vocabulary Trainer!")
    ttk.Label(
        window,
        text=f"Instructions are available at\n{REPOSITORY_URL}\n\nHave fun learning!",
        font=TEXT_FONT,
        justify="center",
    ).pack(padx=PADDING)
    _add_close_button(window)
    show_centered(window)
    return window


def _add_close_button(window: ttk.Toplevel) -> None:
    ttk.Button(window, text="Close", command=window.destroy, bootstyle="secondary").pack(
        pady=PADDING
    )
    window.bind("<Escape>", lambda _event: window.destroy())
    window.bind("<Return>", lambda _event: window.destroy())
