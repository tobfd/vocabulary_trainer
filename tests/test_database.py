import sqlite3
from pathlib import Path

import pytest

from vocabulary_trainer.database import (
    SCHEMA_VERSION,
    DatabaseError,
    DuplicateVocabularyError,
    VocabularyRepository,
)
from vocabulary_trainer.models import Statistic, Vocabulary


def test_add_and_list_vocabulary(repository: VocabularyRepository) -> None:
    stored = repository.add_vocabulary(Vocabulary.create("false, wrong", "falsch"))

    assert stored.id is not None
    assert repository.list_vocabularies() == [stored]
    assert stored.english == ("false", "wrong")


def test_list_keeps_insertion_order(filled_repository: VocabularyRepository) -> None:
    germans = [vocabulary.german for vocabulary in filled_repository.list_vocabularies()]

    assert germans == ["Tür", "falsch", "Hallo"]


def test_add_rejects_duplicates_ignoring_case_whitespace_and_order(
    repository: VocabularyRepository,
) -> None:
    repository.add_vocabulary(Vocabulary.create("false, wrong", "falsch"))

    with pytest.raises(DuplicateVocabularyError):
        repository.add_vocabulary(Vocabulary.create(" Wrong,false ", "Falsch "))
    assert repository.count_vocabularies() == 1


def test_add_vocabularies_skips_duplicates(filled_repository: VocabularyRepository) -> None:
    added = filled_repository.add_vocabularies(
        [
            Vocabulary.create("door", "Tür"),
            Vocabulary.create("window", "Fenster"),
            Vocabulary.create("window", "Fenster"),
        ]
    )

    assert [vocabulary.german for vocabulary in added] == ["Fenster"]
    assert filled_repository.count_vocabularies() == 4


def test_delete_vocabularies(filled_repository: VocabularyRepository) -> None:
    first, second, third = filled_repository.list_vocabularies()
    assert first.id is not None
    assert third.id is not None

    deleted = filled_repository.delete_vocabularies([first.id, third.id])

    assert deleted == 2
    assert filled_repository.list_vocabularies() == [second]


def test_set_wrong_and_list_only_wrong(filled_repository: VocabularyRepository) -> None:
    door = filled_repository.list_vocabularies()[0]
    assert door.id is not None

    filled_repository.set_wrong(door.id, True)
    wrong = filled_repository.list_vocabularies(only_wrong=True)
    assert [vocabulary.german for vocabulary in wrong] == ["Tür"]
    assert wrong[0].is_wrong

    filled_repository.set_wrong(door.id, False)
    assert filled_repository.list_vocabularies(only_wrong=True) == []


def test_statistics_start_at_zero_and_can_be_increased(repository: VocabularyRepository) -> None:
    assert set(repository.get_statistics().values()) == {0}

    repository.increment_statistic(Statistic.CORRECT_ANSWERS)
    repository.increment_statistic(Statistic.IMPORTED_VOCABULARIES, 5)

    statistics = repository.get_statistics()
    assert statistics[Statistic.CORRECT_ANSWERS] == 1
    assert statistics[Statistic.IMPORTED_VOCABULARIES] == 5


def test_statistics_cannot_be_decreased(repository: VocabularyRepository) -> None:
    with pytest.raises(ValueError, match="increased"):
        repository.increment_statistic(Statistic.CORRECT_ANSWERS, -1)


def test_data_persists_between_connections(tmp_path: Path) -> None:
    path = tmp_path / "vocabulary.db"
    with VocabularyRepository(path) as repository:
        repository.add_vocabulary(Vocabulary.create("door", "Tür"))
        repository.increment_statistic(Statistic.WRONG_ANSWERS)

    with VocabularyRepository(path) as repository:
        assert [vocabulary.german for vocabulary in repository.list_vocabularies()] == ["Tür"]
        assert repository.get_statistics()[Statistic.WRONG_ANSWERS] == 1


def test_deleting_a_vocabulary_deletes_its_translations(tmp_path: Path) -> None:
    path = tmp_path / "vocabulary.db"
    with VocabularyRepository(path) as repository:
        stored = repository.add_vocabulary(Vocabulary.create("false, wrong", "falsch"))
        assert stored.id is not None
        repository.delete_vocabularies([stored.id])

    with sqlite3.connect(path) as connection:
        assert connection.execute("SELECT COUNT(*) FROM translations").fetchone() == (0,)
    connection.close()


def test_rejects_database_from_newer_version(tmp_path: Path) -> None:
    path = tmp_path / "vocabulary.db"
    with sqlite3.connect(path) as connection:
        connection.execute(f"PRAGMA user_version = {SCHEMA_VERSION + 1}")
    connection.close()

    with pytest.raises(DatabaseError, match=r"newer|update"):
        VocabularyRepository(path)


def _create_legacy_databases(directory: Path) -> tuple[Path, Path]:
    """Create the two database files the way version 1.x of the application did."""
    vocabulary_path = directory / "vocabulary.db"
    with sqlite3.connect(vocabulary_path) as connection:
        connection.execute(
            "CREATE TABLE vocabularies (id INTEGER PRIMARY KEY, englisch TEXT, german TEXT, "
            "is_wrong INTEGER DEFAULT 0)"
        )
        connection.executemany(
            "INSERT INTO vocabularies (englisch, german, is_wrong) VALUES (?, ?, ?)",
            [
                ("false ,wrong", "falsch", 1),
                ("door", "Tür", 0),
                ("door", "Tür ", 0),  # Duplicate that version 1.x let through.
                ("", "leer", 0),  # Invalid entry.
            ],
        )
    connection.close()

    statistics_path = directory / "statistics.db"
    with sqlite3.connect(statistics_path) as connection:
        connection.execute(
            "CREATE TABLE statistics (correct_answers INTEGER DEFAULT 0, "
            "wrong_answers INTEGER DEFAULT 0, learned_wrong_vocabularies INTEGER DEFAULT 0, "
            "imported_vocabularies INTEGER DEFAULT 0, "
            "manually_added_vocabularies INTEGER DEFAULT 0)"
        )
        connection.execute("INSERT INTO statistics VALUES (7, 3, 2, 10, 4)")
    connection.close()
    return vocabulary_path, statistics_path


def test_migrates_databases_of_version_1(tmp_path: Path) -> None:
    vocabulary_path, statistics_path = _create_legacy_databases(tmp_path)

    with VocabularyRepository(vocabulary_path, legacy_statistics_path=statistics_path) as repo:
        vocabularies = repo.list_vocabularies()
        statistics = repo.get_statistics()

    assert [(v.english, v.german, v.is_wrong) for v in vocabularies] == [
        (("false", "wrong"), "falsch", True),
        (("door",), "Tür", False),
    ]
    assert statistics == {
        Statistic.CORRECT_ANSWERS: 7,
        Statistic.WRONG_ANSWERS: 3,
        Statistic.LEARNED_WRONG_VOCABULARIES: 2,
        Statistic.IMPORTED_VOCABULARIES: 10,
        Statistic.MANUALLY_ADDED_VOCABULARIES: 4,
    }


def test_migration_runs_only_once(tmp_path: Path) -> None:
    vocabulary_path, statistics_path = _create_legacy_databases(tmp_path)
    with VocabularyRepository(vocabulary_path, legacy_statistics_path=statistics_path) as repo:
        repo.increment_statistic(Statistic.CORRECT_ANSWERS)

    with VocabularyRepository(vocabulary_path, legacy_statistics_path=statistics_path) as repo:
        assert repo.get_statistics()[Statistic.CORRECT_ANSWERS] == 8
        assert repo.count_vocabularies() == 2


def test_migration_without_legacy_statistics(tmp_path: Path) -> None:
    with VocabularyRepository(
        tmp_path / "vocabulary.db", legacy_statistics_path=tmp_path / "missing.db"
    ) as repository:
        assert set(repository.get_statistics().values()) == {0}
