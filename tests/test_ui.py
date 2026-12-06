"""Smoke tests that drive the real windows. They are skipped when no display is available."""

from collections.abc import Callable, Iterator
from pathlib import Path

import pytest

tk = pytest.importorskip("tkinter")

from tkinter import filedialog, messagebox  # noqa: E402

from vocabulary_trainer.config import AppConfig, Config, LearningConfig  # noqa: E402
from vocabulary_trainer.database import VocabularyRepository  # noqa: E402
from vocabulary_trainer.models import Statistic, Vocabulary  # noqa: E402
from vocabulary_trainer.ui.main_window import MainWindow  # noqa: E402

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


def _make_window(repository: VocabularyRepository, config: Config) -> MainWindow:
    try:
        return MainWindow(config, repository)
    except tk.TclError as error:
        pytest.skip(f"No display available: {error}")


@pytest.fixture
def main_window(filled_repository: VocabularyRepository, dialogs: Dialogs) -> Iterator[MainWindow]:
    config = Config(learning=LearningConfig(randomize_order=False, max_wrong_attempts=2))
    window = _make_window(filled_repository, config)
    yield window
    window.root.destroy()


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


def test_unknown_theme_falls_back(
    repository: VocabularyRepository, dialogs: Dialogs, caplog: pytest.LogCaptureFixture
) -> None:
    repository.add_vocabulary(Vocabulary.create("door", "Tür"))
    window = _make_window(repository, Config(app=AppConfig(theme="does-not-exist")))
    try:
        assert "Unknown theme" in caplog.text
    finally:
        window.root.destroy()
