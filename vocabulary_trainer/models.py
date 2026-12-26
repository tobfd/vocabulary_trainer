"""Domain models of the vocabulary trainer."""

from __future__ import annotations

import re
import unicodedata
from collections.abc import Iterable
from dataclasses import dataclass
from enum import StrEnum

TRANSLATION_SEPARATOR = ","
"""Separates multiple English translations in user input and in exported files."""

FIELD_SEPARATOR = ":"
"""Separates the English translations from the German word in exported files."""

_WHITESPACE = re.compile(r"\s+")


class InvalidVocabularyError(ValueError):
    """Raised when a vocabulary cannot be created from the given input."""


def normalize_text(text: str) -> str:
    """Trim the text and collapse every run of whitespace into a single space."""
    return _WHITESPACE.sub(" ", text).strip()


def _normalize_answer(text: str, *, case_sensitive: bool) -> str:
    normalized = unicodedata.normalize("NFC", normalize_text(text))
    return normalized if case_sensitive else normalized.casefold()


@dataclass(frozen=True, slots=True)
class Vocabulary:
    """A German word together with all of its accepted English translations.

    Instances are immutable. Use :meth:`create` to build one from user input, which
    normalizes and validates the values.
    """

    german: str
    english: tuple[str, ...]
    id: int | None = None
    is_wrong: bool = False

    @classmethod
    def create(cls, english: str | Iterable[str], german: str) -> Vocabulary:
        """Create a validated vocabulary from user input.

        Parameters
        ----------
        english
            Either a comma-separated string (``"false, wrong"``) or an iterable of
            translations. Whitespace is normalized, empty entries and duplicates
            (ignoring case) are dropped while keeping the original order.
        german
            The German word.

        Raises
        ------
        InvalidVocabularyError
            If no translation or no German word is left after normalization, or if a
            translation contains the field separator used by the export format.
        """
        if isinstance(english, str):
            english = english.split(TRANSLATION_SEPARATOR)

        translations: list[str] = []
        seen: set[str] = set()
        for translation in map(normalize_text, english):
            if translation and translation.casefold() not in seen:
                seen.add(translation.casefold())
                translations.append(translation)

        german = normalize_text(german)
        if not translations:
            raise InvalidVocabularyError("Please enter at least one English translation.")
        if not german:
            raise InvalidVocabularyError("Please enter the German word.")
        if any(FIELD_SEPARATOR in translation for translation in translations):
            raise InvalidVocabularyError(
                f"English translations must not contain '{FIELD_SEPARATOR}'."
            )
        return cls(german=german, english=tuple(translations))

    @property
    def english_text(self) -> str:
        """All English translations joined for display, e.g. ``"false, wrong"``."""
        return f"{TRANSLATION_SEPARATOR} ".join(self.english)

    @property
    def identity_key(self) -> str:
        """A key that is equal for vocabularies that only differ in case or translation order.

        It is used to detect duplicates.
        """
        translations = sorted(translation.casefold() for translation in self.english)
        return "\x1e".join([self.german.casefold(), "\x1f".join(translations)])

    def accepts(self, answer: str, *, case_sensitive: bool = False) -> bool:
        """Return whether ``answer`` is one of the accepted English translations."""
        normalized_answer = _normalize_answer(answer, case_sensitive=case_sensitive)
        return any(
            normalized_answer == _normalize_answer(translation, case_sensitive=case_sensitive)
            for translation in self.english
        )


class Statistic(StrEnum):
    """The lifetime counters that are shown in the statistics window."""

    CORRECT_ANSWERS = "correct_answers"
    WRONG_ANSWERS = "wrong_answers"
    LEARNED_WRONG_VOCABULARIES = "learned_wrong_vocabularies"
    IMPORTED_VOCABULARIES = "imported_vocabularies"
    MANUALLY_ADDED_VOCABULARIES = "manually_added_vocabularies"

    @property
    def label(self) -> str:
        """A human-readable name of the counter."""
        return self.value.replace("_", " ").capitalize()
