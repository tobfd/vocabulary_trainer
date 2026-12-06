"""The window in which vocabularies are managed."""

from __future__ import annotations

import logging
import tkinter as tk
from pathlib import Path
from tkinter import filedialog, messagebox

import ttkbootstrap as ttk

from vocabulary_trainer.database import DuplicateVocabularyError, VocabularyRepository
from vocabulary_trainer.models import InvalidVocabularyError, Statistic, Vocabulary
from vocabulary_trainer.transfer import read_vocabulary_file, write_vocabulary_file
from vocabulary_trainer.ui.common import (
    PADDING,
    SMALL_FONT,
    TEXT_FONT,
    add_title,
    create_dialog,
    show_centered,
)

logger = logging.getLogger(__name__)

FILE_TYPES = [("Text files", "*.txt"), ("All files", "*.*")]
COLUMN_WIDTH = 220
ACTION_BUTTON_WIDTH = 12
MAX_REPORTED_LINES = 10


def _plural(count: int, singular: str, plural: str | None = None) -> str:
    return f"{count} {singular if count == 1 else plural or singular + 's'}"


class VocabularyWindow:
    """Lists all vocabularies and lets the user add, remove, import and export them."""

    def __init__(self, parent: tk.Misc, repository: VocabularyRepository, rows: int) -> None:
        self._repository = repository

        self.window = create_dialog(parent, "Vocabularies")
        add_title(self.window, "Vocabularies")

        body = ttk.Frame(self.window, padding=(PADDING, 0, PADDING, PADDING))
        body.pack(fill="both", expand=True)
        body.columnconfigure(0, weight=1)
        body.rowconfigure(0, weight=1)

        # List of vocabularies. The item ids of the tree are the database ids.
        self.tree = ttk.Treeview(body, columns=("english", "german"), show="headings", height=rows)
        self.tree.heading("english", text="English", anchor="w")
        self.tree.heading("german", text="German", anchor="w")
        self.tree.column("english", width=COLUMN_WIDTH)
        self.tree.column("german", width=COLUMN_WIDTH)
        scrollbar = ttk.Scrollbar(body, orient="vertical", command=self.tree.yview)
        self.tree.configure(yscrollcommand=scrollbar.set)
        self.tree.grid(row=0, column=0, columnspan=2, sticky="nsew")
        scrollbar.grid(row=0, column=2, sticky="ns")

        self._count = ttk.Label(body, font=SMALL_FONT)
        self._count.grid(row=1, column=0, columnspan=3, sticky="w", pady=(5, 10))

        # Input fields
        ttk.Label(body, text="English (separate translations with commas)", font=TEXT_FONT).grid(
            row=2, column=0, columnspan=3, sticky="w"
        )
        self.english = tk.StringVar(self.window)
        self.english_entry = ttk.Entry(body, textvariable=self.english, font=TEXT_FONT)
        self.english_entry.grid(row=3, column=0, columnspan=3, sticky="ew", pady=(0, 10))

        ttk.Label(body, text="German", font=TEXT_FONT).grid(
            row=4, column=0, columnspan=3, sticky="w"
        )
        self.german = tk.StringVar(self.window)
        german_entry = ttk.Entry(body, textvariable=self.german, font=TEXT_FONT)
        german_entry.grid(row=5, column=0, columnspan=3, sticky="ew")

        # Buttons
        buttons = ttk.Frame(body)
        buttons.grid(row=6, column=0, columnspan=3, pady=(PADDING, 0))
        actions = (
            ("Add", self.add, "success"),
            ("Remove", self.remove_selected, "danger"),
            ("Import", self.import_file, "primary"),
            ("Export", self.export_file, "primary"),
        )
        for column, (text, command, style) in enumerate(actions):
            ttk.Button(
                buttons, text=text, command=command, bootstyle=style, width=ACTION_BUTTON_WIDTH
            ).grid(row=0, column=column, padx=5)

        self.window.bind("<Return>", lambda _event: self.add())
        self.tree.bind("<Delete>", lambda _event: self.remove_selected())
        self.window.bind("<Escape>", lambda _event: self.window.destroy())

        self._reload()
        show_centered(self.window)
        self.english_entry.focus_set()

    def add(self) -> None:
        """Add the vocabulary entered in the input fields."""
        try:
            vocabulary = self._repository.add_vocabulary(
                Vocabulary.create(self.english.get(), self.german.get())
            )
        except (InvalidVocabularyError, DuplicateVocabularyError) as error:
            messagebox.showerror("Cannot add vocabulary", str(error), parent=self.window)
            return
        self._repository.increment_statistic(Statistic.MANUALLY_ADDED_VOCABULARIES)
        logger.debug("Added %s", vocabulary)

        self._insert(vocabulary)
        self.tree.see(str(vocabulary.id))
        self._update_count()
        self.english.set("")
        self.german.set("")
        self.english_entry.focus_set()

    def remove_selected(self) -> None:
        """Remove the selected vocabularies after asking for confirmation."""
        selection = self.tree.selection()
        if not selection:
            messagebox.showinfo(
                "Remove", "Please select the vocabularies to remove first.", parent=self.window
            )
            return
        if len(selection) > 1 and not messagebox.askyesno(
            "Remove", f"Remove {len(selection)} vocabularies?", parent=self.window
        ):
            return
        removed = self._repository.delete_vocabularies(int(item) for item in selection)
        self.tree.delete(*selection)
        self._update_count()
        logger.debug("Removed %d vocabularies", removed)

    def import_file(self) -> None:
        """Import vocabularies from a text file chosen by the user."""
        file_name = filedialog.askopenfilename(
            parent=self.window, title="Import vocabularies", filetypes=FILE_TYPES
        )
        if not file_name:
            return
        try:
            result = read_vocabulary_file(Path(file_name))
        except (OSError, UnicodeDecodeError) as error:
            logger.warning("Could not read %s", file_name, exc_info=True)
            messagebox.showerror(
                "Import failed", f"Could not read the file:\n{error}", parent=self.window
            )
            return

        added = self._repository.add_vocabularies(result.vocabularies)
        if added:
            self._repository.increment_statistic(Statistic.IMPORTED_VOCABULARIES, len(added))
        for vocabulary in added:
            self._insert(vocabulary)
        self._update_count()

        for line in result.invalid_lines:
            logger.info(
                "Skipped line %d of %s (%s): %r", line.number, file_name, line.reason, line.content
            )
        summary = [f"Imported {_plural(len(added), 'vocabulary', 'vocabularies')}."]
        duplicates = len(result.vocabularies) - len(added)
        if duplicates:
            summary.append(f"Skipped {_plural(duplicates, 'duplicate')}.")
        if result.invalid_lines:
            numbers = ", ".join(
                str(line.number) for line in result.invalid_lines[:MAX_REPORTED_LINES]
            )
            more = ", …" if len(result.invalid_lines) > MAX_REPORTED_LINES else ""
            summary.append(
                f"Skipped {_plural(len(result.invalid_lines), 'invalid line')} ({numbers}{more})."
            )
        messagebox.showinfo("Import finished", "\n".join(summary), parent=self.window)

    def export_file(self) -> None:
        """Export all vocabularies to a text file chosen by the user."""
        vocabularies = self._repository.list_vocabularies()
        if not vocabularies:
            messagebox.showerror(
                "Export", "There are no vocabularies to export.", parent=self.window
            )
            return
        file_name = filedialog.asksaveasfilename(
            parent=self.window,
            title="Export vocabularies",
            defaultextension=".txt",
            initialfile="vocabularies.txt",
            filetypes=FILE_TYPES,
        )
        if not file_name:
            return
        try:
            write_vocabulary_file(Path(file_name), vocabularies)
        except OSError as error:
            logger.warning("Could not write %s", file_name, exc_info=True)
            messagebox.showerror(
                "Export failed", f"Could not write the file:\n{error}", parent=self.window
            )
            return
        messagebox.showinfo(
            "Export finished",
            f"Exported {_plural(len(vocabularies), 'vocabulary', 'vocabularies')}.",
            parent=self.window,
        )

    def _reload(self) -> None:
        self.tree.delete(*self.tree.get_children())
        for vocabulary in self._repository.list_vocabularies():
            self._insert(vocabulary)
        self._update_count()

    def _insert(self, vocabulary: Vocabulary) -> None:
        self.tree.insert(
            "", "end", iid=str(vocabulary.id), values=(vocabulary.english_text, vocabulary.german)
        )

    def _update_count(self) -> None:
        self._count.configure(
            text=_plural(len(self.tree.get_children()), "vocabulary", "vocabularies")
        )
