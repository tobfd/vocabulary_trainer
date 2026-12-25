"""SQLite persistence for vocabularies and statistics."""

from __future__ import annotations

import logging
import sqlite3
from collections.abc import Iterable
from itertools import groupby
from operator import itemgetter
from pathlib import Path
from types import TracebackType
from typing import Self

from vocabulary_trainer.models import InvalidVocabularyError, Statistic, Vocabulary

logger = logging.getLogger(__name__)

SCHEMA_VERSION = 1
"""The schema version this code expects, stored in ``PRAGMA user_version``."""

_SCHEMA = (
    """
    CREATE TABLE vocabularies (
        id INTEGER PRIMARY KEY,
        german TEXT NOT NULL CHECK (german <> ''),
        identity_key TEXT NOT NULL UNIQUE,
        is_wrong INTEGER NOT NULL DEFAULT 0 CHECK (is_wrong IN (0, 1))
    )
    """,
    """
    CREATE TABLE translations (
        vocabulary_id INTEGER NOT NULL REFERENCES vocabularies (id) ON DELETE CASCADE,
        position INTEGER NOT NULL,
        english TEXT NOT NULL CHECK (english <> ''),
        PRIMARY KEY (vocabulary_id, position)
    )
    """,
    """
    CREATE TABLE statistics (
        name TEXT PRIMARY KEY,
        value INTEGER NOT NULL DEFAULT 0 CHECK (value >= 0)
    )
    """,
)


class DatabaseError(Exception):
    """Raised when the database cannot be used by this version of the application."""


class DuplicateVocabularyError(Exception):
    """Raised when a vocabulary that already exists is added again."""


class VocabularyRepository:
    """Stores vocabularies and statistics in a single SQLite database.

    The schema is created or migrated automatically when the repository is opened,
    including databases written by version 1.x of the application.

    Parameters
    ----------
    path
        The database file, or ``":memory:"`` for a temporary in-memory database.
    legacy_statistics_path
        The separate statistics database used by version 1.x. When the database is
        migrated from 1.x, its counters are carried over.
    """

    def __init__(self, path: Path | str, *, legacy_statistics_path: Path | None = None) -> None:
        # Foreign keys can only be enabled outside of a transaction, so the connection
        # starts in autocommit mode and switches to explicit transactions afterwards.
        self._connection = sqlite3.connect(path, autocommit=True)
        try:
            self._connection.execute("PRAGMA foreign_keys = ON")
            self._connection.autocommit = False
            self._migrate(legacy_statistics_path)
        except BaseException:
            self._connection.close()
            raise

    def __enter__(self) -> Self:
        return self

    def __exit__(
        self,
        exc_type: type[BaseException] | None,
        exc_value: BaseException | None,
        traceback: TracebackType | None,
    ) -> None:
        self.close()

    def close(self) -> None:
        """Close the database connection."""
        self._connection.close()

    # Vocabularies

    def add_vocabulary(self, vocabulary: Vocabulary) -> Vocabulary:
        """Store a new vocabulary and return it with its database id.

        Raises
        ------
        DuplicateVocabularyError
            If an equal vocabulary already exists (see :attr:`Vocabulary.identity_key`).
        """
        with self._connection:
            stored = self._insert(vocabulary)
        if stored is None:
            raise DuplicateVocabularyError(
                f"'{vocabulary.english_text} - {vocabulary.german}' already exists."
            )
        return stored

    def add_vocabularies(self, vocabularies: Iterable[Vocabulary]) -> list[Vocabulary]:
        """Store all vocabularies that do not exist yet in a single transaction.

        Returns the vocabularies that were added, with their database ids.
        """
        with self._connection:
            inserted = (self._insert(vocabulary) for vocabulary in vocabularies)
            return [vocabulary for vocabulary in inserted if vocabulary is not None]

    def list_vocabularies(self, *, only_wrong: bool = False) -> list[Vocabulary]:
        """Return all vocabularies in the order they were added.

        Parameters
        ----------
        only_wrong
            Only return vocabularies that are marked as answered wrong.
        """
        rows = self._connection.execute(
            """
            SELECT v.id, v.german, v.is_wrong, t.english
            FROM vocabularies AS v
            JOIN translations AS t ON t.vocabulary_id = v.id
            WHERE v.is_wrong = 1 OR NOT ?
            ORDER BY v.id, t.position
            """,
            (only_wrong,),
        ).fetchall()
        return [
            Vocabulary(
                id=vocabulary_id,
                german=german,
                is_wrong=bool(is_wrong),
                english=tuple(row[3] for row in group),
            )
            for (vocabulary_id, german, is_wrong), group in groupby(rows, key=itemgetter(0, 1, 2))
        ]

    def count_vocabularies(self) -> int:
        """Return the number of stored vocabularies."""
        (count,) = self._connection.execute("SELECT COUNT(*) FROM vocabularies").fetchone()
        return int(count)

    def delete_vocabularies(self, vocabulary_ids: Iterable[int]) -> int:
        """Delete the vocabularies with the given ids and return how many were deleted."""
        with self._connection:
            cursor = self._connection.executemany(
                "DELETE FROM vocabularies WHERE id = ?", ((id_,) for id_ in vocabulary_ids)
            )
        return cursor.rowcount

    def set_wrong(self, vocabulary_id: int, is_wrong: bool) -> None:  # noqa: FBT001
        """Mark a vocabulary as answered wrong, or remove that mark."""
        with self._connection:
            self._connection.execute(
                "UPDATE vocabularies SET is_wrong = ? WHERE id = ?", (is_wrong, vocabulary_id)
            )

    # Statistics

    def get_statistics(self) -> dict[Statistic, int]:
        """Return the current value of every statistic."""
        values = dict(self._connection.execute("SELECT name, value FROM statistics").fetchall())
        return {statistic: int(values.get(statistic.value, 0)) for statistic in Statistic}

    def increment_statistic(self, statistic: Statistic, amount: int = 1) -> None:
        """Increase a statistic by ``amount``."""
        if amount < 0:
            raise ValueError("Statistics can only be increased.")
        with self._connection:
            self._connection.execute(
                """
                INSERT INTO statistics (name, value) VALUES (?, ?)
                ON CONFLICT (name) DO UPDATE SET value = value + excluded.value
                """,
                (statistic.value, amount),
            )

    # Internals

    def _insert(self, vocabulary: Vocabulary) -> Vocabulary | None:
        """Insert a vocabulary inside the current transaction; return ``None`` if it exists."""
        cursor = self._connection.execute(
            "INSERT OR IGNORE INTO vocabularies (german, identity_key, is_wrong) VALUES (?, ?, ?)",
            (vocabulary.german, vocabulary.identity_key, vocabulary.is_wrong),
        )
        if cursor.rowcount == 0 or cursor.lastrowid is None:
            return None
        vocabulary_id = cursor.lastrowid
        self._connection.executemany(
            "INSERT INTO translations (vocabulary_id, position, english) VALUES (?, ?, ?)",
            (
                (vocabulary_id, position, english)
                for position, english in enumerate(vocabulary.english)
            ),
        )
        return Vocabulary(
            id=vocabulary_id,
            german=vocabulary.german,
            english=vocabulary.english,
            is_wrong=vocabulary.is_wrong,
        )

    def _migrate(self, legacy_statistics_path: Path | None) -> None:
        (version,) = self._connection.execute("PRAGMA user_version").fetchone()
        if version > SCHEMA_VERSION:
            raise DatabaseError(
                f"The database has schema version {version}, but this version of the "
                f"application only supports up to version {SCHEMA_VERSION}. "
                "Please update the application."
            )
        if version == SCHEMA_VERSION:
            return

        logger.info("Migrating database from schema version %s to %s", version, SCHEMA_VERSION)
        with self._connection:
            legacy_rows = self._take_legacy_vocabularies()
            for statement in _SCHEMA:
                self._connection.execute(statement)
            self._import_legacy_vocabularies(legacy_rows)
            self._import_legacy_statistics(legacy_statistics_path)
            # PRAGMA statements do not support parameters; the value is a trusted constant.
            self._connection.execute(f"PRAGMA user_version = {SCHEMA_VERSION:d}")

    def _take_legacy_vocabularies(self) -> list[tuple[str, str, int]]:
        """Read and drop the vocabulary table of version 1.x, if there is one."""
        columns = {row[1] for row in self._connection.execute("PRAGMA table_info(vocabularies)")}
        if "englisch" not in columns:
            return []
        rows: list[tuple[str, str, int]] = self._connection.execute(
            "SELECT englisch, german, is_wrong FROM vocabularies ORDER BY id"
        ).fetchall()
        self._connection.execute("DROP TABLE vocabularies")
        return rows

    def _import_legacy_vocabularies(self, rows: list[tuple[str, str, int]]) -> None:
        imported = 0
        for english, german, is_wrong in rows:
            try:
                vocabulary = Vocabulary.create(english or "", german or "")
            except InvalidVocabularyError as error:
                logger.warning("Skipping invalid vocabulary %r - %r: %s", english, german, error)
                continue
            if self._insert(
                Vocabulary(vocabulary.german, vocabulary.english, None, bool(is_wrong))
            ):
                imported += 1
        if rows:
            logger.info("Migrated %d of %d vocabularies", imported, len(rows))

    def _import_legacy_statistics(self, legacy_statistics_path: Path | None) -> None:
        values = dict.fromkeys((statistic.value for statistic in Statistic), 0)
        if legacy_statistics_path is not None and legacy_statistics_path.is_file():
            values.update(_read_legacy_statistics(legacy_statistics_path))
        self._connection.executemany(
            "INSERT OR IGNORE INTO statistics (name, value) VALUES (?, ?)", values.items()
        )


def _read_legacy_statistics(path: Path) -> dict[str, int]:
    """Read the counters from the statistics database of version 1.x."""
    known = {statistic.value for statistic in Statistic}
    try:
        with sqlite3.connect(f"{path.resolve().as_uri()}?mode=ro", uri=True) as connection:
            cursor = connection.execute("SELECT * FROM statistics LIMIT 1")
            row = cursor.fetchone()
            names = [description[0] for description in cursor.description]
        connection.close()
    except sqlite3.Error:
        logger.warning("Could not read legacy statistics from %s", path, exc_info=True)
        return {}
    if row is None:
        return {}
    logger.info("Migrating statistics from %s", path)
    return {
        name: int(value)
        for name, value in zip(names, row, strict=True)
        if name in known and isinstance(value, int) and value >= 0
    }
