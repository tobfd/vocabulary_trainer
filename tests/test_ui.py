"""Smoke tests that drive the real windows.

ttkbootstrap allows only one root window per process, so all tests share one root and
every test removes the widgets it created. On Linux the tests are skipped when there is
no display; run them with ``xvfb-run pytest``.
"""

import os
import sys
from collections.abc import Callable, Iterator
from pathlib import Path

import pytest

pytest.importorskip("tkinter")

from tkinter import filedialog, messagebox

import ttkbootstrap as ttk

from vocabulary_trainer.config import DEFAULT_THEME, Config, LearningConfig
from vocabulary_trainer.database import VocabularyRepository
from vocabulary_trainer.models import Statistic
from vocabulary_trainer.ui.main_window import (
    MainWindow,
    apply_theme,
    create_root,
)

pytestmark = pytest.mark.gui


class Dialogs:
    """Records message boxes instead of showing them."""

    def __init__(self, monkeypatch: pytest.MonkeyPatch) -> None:
        self.shown: list[tuple[str, str]] = []
        self.answer_yes = True
        for name in ("showinfo", "showerror"):
            monkeypatch.setattr(messagebox, name, self._recorder(name))
        monkeypatch.setattr(messagebox, "askyesno", self._ask)

    def _recorder(self, kind: str) -> Callable[..., str]:
        def record(title: str, message: str, **_kwargs: object) -> str:
            self.shown.append((kind, f"{title}: {message}"))
            return "ok"

        return record

    def _ask(self, title: str, message: str, **_kwargs: object) -> bool:
        self.shown.append(("askyesno", f"{title}: {message}"))
        return self.answer_yes


@pytest.fixture
def dialogs(monkeypatch: pytest.MonkeyPatch) -> Dialogs:
    return Dialogs(monkeypatch)


@pytest.fixture(scope="session")
def root() -> Iterator[ttk.App]:
    if sys.platform.startswith("linux") and not os.environ.get("DISPLAY"):
        pytest.skip("No display available")
    root = create_root(DEFAULT_THEME)
    yield root
    root.destroy()


@pytest.fixture
def main_window(
    root: ttk.App, filled_repository: VocabularyRepository, dialogs: Dialogs
) -> Iterator[MainWindow]:
    config = Config(learning=LearningConfig(randomize_order=False, max_wrong_attempts=2))
    window = MainWindow(root, config, filled_repository)
    yield window
    for child in root.winfo_children():
        child.destroy()
    root.unbind("<Return>")


def test_learning_session(main_window: MainWindow, filled_repository: VocabularyRepository) -> None:
    learn = main_window.learn_all()
    assert learn is not None

    learn.answer.set("")
    learn.submit()  # Empty answers are ignored.
    learn.answer.set("gate")
    learn.submit()  # First wrong attempt: retry.
    assert learn.window.winfo_exists()
    learn.answer.set("door")
    learn.submit()
    learn.answer.set("wrong")
    learn.submit()
    learn.answer.set("x")
    learn.submit()
    learn.answer.set("y")
    learn.submit()  # Second wrong attempt: counts as wrong and finishes the session.

    assert not learn.window.winfo_exists()
    statistics = filled_repository.get_statistics()
    assert statistics[Statistic.CORRECT_ANSWERS] == 2
    assert statistics[Statistic.WRONG_ANSWERS] == 1


def test_learn_wrong_without_wrong_vocabularies(main_window: MainWindow, dialogs: Dialogs) -> None:
    assert main_window.learn_wrong() is None
    assert dialogs.shown[0][0] == "showinfo"


def test_vocabulary_window(
    main_window: MainWindow,
    filled_repository: VocabularyRepository,
    dialogs: Dialogs,
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    window = main_window.open_vocabularies()
    assert len(window.tree.get_children()) == 3

    # Add
    window.english.set("window ")
    window.german.set("Fenster")
    window.add()
    assert len(window.tree.get_children()) == 4
    assert window.english.get() == ""

    # Duplicate
    window.english.set("Window")
    window.german.set("fenster")
    window.add()
    assert dialogs.shown[-1][0] == "showerror"
    assert filled_repository.count_vocabularies() == 4

    # Remove two entries after confirmation
    window.tree.selection_set(window.tree.get_children()[:2])
    window.remove_selected()
    assert filled_repository.count_vocabularies() == 2
    assert len(window.tree.get_children()) == 2

    # Export and import again
    export_file = tmp_path / "export.txt"
    monkeypatch.setattr(filedialog, "asksaveasfilename", lambda **_kwargs: str(export_file))
    window.export_file()
    assert export_file.read_text(encoding="utf-8").count("\n") == 2

    import_file = tmp_path / "import.txt"
    import_file.write_text("door:Tür\nhello:Hallo\nbroken line\n", encoding="utf-8")
    monkeypatch.setattr(filedialog, "askopenfilename", lambda **_kwargs: str(import_file))
    window.import_file()
    assert filled_repository.count_vocabularies() == 3
    assert "Imported 1 vocabulary" in dialogs.shown[-1][1]
    assert "1 duplicate" in dialogs.shown[-1][1]
    assert "1 invalid line" in dialogs.shown[-1][1]
    assert filled_repository.get_statistics()[Statistic.IMPORTED_VOCABULARIES] == 1


def test_statistics_and_welcome_windows(main_window: MainWindow) -> None:
    main_window.open_statistics()
    main_window.show_welcome()


def test_unknown_theme_falls_back(root: ttk.App, caplog: pytest.LogCaptureFixture) -> None:
    apply_theme("does-not-exist")

    assert "Unknown theme" in caplog.text
    assert ttk.Style().theme_use() == DEFAULT_THEME


def test_switch_theme(root: ttk.App) -> None:
    try:
        apply_theme("nord-light")
        assert ttk.Style().theme_use() == "nord-light"
    finally:
        apply_theme(DEFAULT_THEME)


def test_main_starts_and_closes_the_application(
    root: ttk.App, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    from vocabulary_trainer import __main__ as entry_point  # noqa: PLC0415

    # The application must reuse the shared root, since ttkbootstrap allows only one.
    monkeypatch.setattr("vocabulary_trainer.ui.main_window.create_root", lambda _theme: root)
    monkeypatch.setattr(root, "destroy", root.quit)
    monkeypatch.setenv("VOCABULARY_TRAINER_DATA_DIR", str(tmp_path))
    monkeypatch.setattr(entry_point, "SMOKE_TEST_DURATION_MS", 100)

    try:
        assert entry_point.main(["--smoke-test", "--first-run"]) == 0
    finally:
        for child in root.winfo_children():
            child.destroy()
        root.unbind("<Return>")

    log = (tmp_path / "vocabulary_trainer.log").read_text(encoding="utf-8")
    assert "Exiting" in log
    assert (tmp_path / "vocabulary.db").is_file()
