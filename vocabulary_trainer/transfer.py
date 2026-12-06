"""Reading and writing vocabulary text files.

Each line of a file holds one vocabulary: the English translations separated by
commas, a colon and the German word, for example ``false, wrong:falsch``.
"""

from __future__ import annotations

from collections.abc import Iterable
from dataclasses import dataclass, field
from pathlib import Path

from vocabulary_trainer.models import (
    FIELD_SEPARATOR,
    TRANSLATION_SEPARATOR,
    InvalidVocabularyError,
    Vocabulary,
)

FILE_ENCODING = "utf-8"


@dataclass(frozen=True, slots=True)
class InvalidLine:
    """A line of a vocabulary file that could not be read."""

    number: int
    content: str
    reason: str


@dataclass(frozen=True, slots=True)
class ParseResult:
    """The vocabularies found in a file and the lines that had to be skipped."""

    vocabularies: list[Vocabulary] = field(default_factory=list)
    invalid_lines: list[InvalidLine] = field(default_factory=list)


def parse_vocabularies(text: str) -> ParseResult:
    """Parse the content of a vocabulary file.

    Blank lines are ignored. Lines that are not in the expected format are reported in
    :attr:`ParseResult.invalid_lines` instead of aborting the whole import.
    """
    result = ParseResult()
    for number, line in enumerate(text.splitlines(), start=1):
        if not line.strip():
            continue
        english, separator, german = line.partition(FIELD_SEPARATOR)
        if not separator:
            result.invalid_lines.append(
                InvalidLine(number, line, f"missing '{FIELD_SEPARATOR}' separator")
            )
            continue
        try:
            result.vocabularies.append(Vocabulary.create(english, german))
        except InvalidVocabularyError as error:
            result.invalid_lines.append(InvalidLine(number, line, str(error)))
    return result


def format_vocabularies(vocabularies: Iterable[Vocabulary]) -> str:
    """Format vocabularies in the file format understood by :func:`parse_vocabularies`."""
    return "".join(
        f"{TRANSLATION_SEPARATOR.join(vocabulary.english)}{FIELD_SEPARATOR}{vocabulary.german}\n"
        for vocabulary in vocabularies
    )


def read_vocabulary_file(path: Path) -> ParseResult:
    """Read and parse a vocabulary file. A UTF-8 byte order mark is ignored."""
    return parse_vocabularies(path.read_text(encoding=f"{FILE_ENCODING}-sig"))


def write_vocabulary_file(path: Path, vocabularies: Iterable[Vocabulary]) -> None:
    """Write vocabularies to a file, replacing its previous content."""
    path.write_text(format_vocabularies(vocabularies), encoding=FILE_ENCODING)
