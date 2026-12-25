"""The window in which vocabularies are learned."""

from __future__ import annotations

import tkinter as tk
from tkinter import messagebox

import ttkbootstrap as ttk

from vocabulary_trainer.config import LearningConfig
from vocabulary_trainer.models import normalize_text
from vocabulary_trainer.session import AnswerResult, LearningMode, LearningSession
from vocabulary_trainer.ui.common import (
    HEADING_FONT,
    PADDING,
    SMALL_FONT,
    TEXT_FONT,
    add_title,
    create_dialog,
    show_centered,
)

ENTRY_WIDTH = 30
PROMPT_WRAP_LENGTH = 450


class LearnWindow:
    """Asks the vocabularies of a :class:`LearningSession` one after another."""

    def __init__(self, parent: tk.Misc, session: LearningSession, settings: LearningConfig) -> None:
        self._session = session
        self._settings = settings

        title = "Learn wrong vocabularies" if session.mode is LearningMode.WRONG else "Learn"
        self.window = create_dialog(parent, title)
        add_title(self.window, title)

        self._progress = ttk.Label(self.window, font=SMALL_FONT)
        self._progress.pack(padx=PADDING)

        self._prompt = ttk.Label(
            self.window,
            font=HEADING_FONT,
            justify="center",
            anchor="center",
            wraplength=PROMPT_WRAP_LENGTH,
        )
        self._prompt.pack(padx=PADDING, pady=PADDING, fill="x")

        self.answer = tk.StringVar(self.window)
        self.entry = ttk.Entry(
            self.window, textvariable=self.answer, font=TEXT_FONT, width=ENTRY_WIDTH
        )
        self.entry.pack(padx=PADDING)

        self._feedback = ttk.Label(self.window, font=SMALL_FONT, bootstyle="danger")
        self._feedback.pack(padx=PADDING, pady=(5, 0))

        self.submit_button = ttk.Button(
            self.window, text="Submit", command=self.submit, bootstyle="success"
        )
        self.submit_button.pack(padx=PADDING, pady=PADDING)
        self.window.bind("<Return>", lambda _event: self.submit())
        self.window.bind("<Escape>", lambda _event: self.window.destroy())

        self._show_current()
        show_centered(self.window)
        self.entry.focus_set()

    def submit(self) -> None:
        """Check the entered answer and continue with the next vocabulary."""
        answer = self.answer.get()
        if not normalize_text(answer) or self._session.is_finished:
            return

        feedback = self._session.submit(answer)
        if feedback.result is AnswerResult.RETRY:
            attempts = "attempt" if feedback.attempts_left == 1 else "attempts"
            self._feedback.configure(text=f"Not quite. {feedback.attempts_left} {attempts} left.")
            self.entry.select_range(0, tk.END)
            return

        if feedback.result is AnswerResult.CORRECT and self._settings.show_correct_messagebox:
            messagebox.showinfo("Correct", "Correct answer!", parent=self.window)
        elif feedback.result is AnswerResult.WRONG:
            solution = (
                f"\nCorrect answer: {feedback.vocabulary.english_text}"
                if self._settings.show_solution_after_wrong
                else ""
            )
            messagebox.showerror("Incorrect", f"Wrong answer!{solution}", parent=self.window)

        if self._session.current is None:
            self._finish()
        else:
            self._show_current()

    def _show_current(self) -> None:
        vocabulary = self._session.current
        if vocabulary is None:
            return
        self._progress.configure(
            text=f"Vocabulary {self._session.position} of {self._session.total}"
        )
        self._prompt.configure(text=f"What is “{vocabulary.german}” in English?")
        self._feedback.configure(text="")
        self.answer.set("")
        self.entry.focus_set()

    def _finish(self) -> None:
        parent = self.window.master
        self.window.destroy()
        if self._settings.show_stats:
            messagebox.showinfo(
                "Session finished",
                f"Correct answers: {self._session.correct_count}\n"
                f"Wrong answers: {self._session.wrong_count}",
                parent=parent,
            )
