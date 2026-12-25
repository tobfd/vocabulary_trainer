"""Shared helpers and constants of the user interface."""

from __future__ import annotations

import tkinter as tk

import ttkbootstrap as ttk

FONT_FAMILY = "Calibri"
TITLE_FONT = (FONT_FAMILY, 24, "bold")
HEADING_FONT = (FONT_FAMILY, 20)
TEXT_FONT = (FONT_FAMILY, 16)
SMALL_FONT = (FONT_FAMILY, 12)

PADDING = 20
BUTTON_WIDTH = 25


def create_dialog(parent: tk.Misc, title: str) -> ttk.Toplevel:
    """Create a modal window that stays on top of ``parent`` and receives all input."""
    window = ttk.Toplevel(title=title, transient=parent)
    window.withdraw()  # Shown by show_centered() once the content is in place.
    return window


def show_centered(window: tk.Toplevel | tk.Tk, *, modal: bool = True) -> None:
    """Show a window centered on the screen, sized to fit its content."""
    window.update_idletasks()
    width, height = window.winfo_reqwidth(), window.winfo_reqheight()
    x = (window.winfo_screenwidth() - width) // 2
    y = (window.winfo_screenheight() - height) // 2
    window.geometry(f"+{max(x, 0)}+{max(y, 0)}")
    window.deiconify()
    if modal:
        window.grab_set()
    window.focus_set()


def add_title(parent: tk.Misc, text: str) -> ttk.Label:
    """Add the bold title shown at the top of every window."""
    label = ttk.Label(parent, text=text, font=TITLE_FONT)
    label.pack(padx=PADDING, pady=(PADDING, 10))
    return label
