from pathlib import Path

from vocabulary_trainer.models import Vocabulary
from vocabulary_trainer.transfer import (
    format_vocabularies,
    parse_vocabularies,
    read_vocabulary_file,
    write_vocabulary_file,
)


def test_parse_valid_lines() -> None:
    result = parse_vocabularies("false,wrong:Falsch\ndoor:Tür\nexam, test : Test\n")

    assert [(v.english, v.german) for v in result.vocabularies] == [
        (("false", "wrong"), "Falsch"),
        (("door",), "Tür"),
        (("exam", "test"), "Test"),
    ]
    assert result.invalid_lines == []


def test_parse_skips_blank_lines_and_reports_invalid_ones() -> None:
    result = parse_vocabularies("door:Tür\n\n   \nno separator\n:leer\nwindow:\r\nhello:Hallo")

    assert [v.german for v in result.vocabularies] == ["Tür", "Hallo"]
    assert [line.number for line in result.invalid_lines] == [4, 5, 6]
    assert "separator" in result.invalid_lines[0].reason


def test_parse_allows_colons_in_german_word() -> None:
    result = parse_vocabularies("ratio:Verhältnis 1:2")

    assert result.vocabularies[0].german == "Verhältnis 1:2"


def test_format_vocabularies() -> None:
    vocabularies = [Vocabulary.create("false, wrong", "falsch"), Vocabulary.create("door", "Tür")]

    assert format_vocabularies(vocabularies) == "false,wrong:falsch\ndoor:Tür\n"


def test_file_round_trip(tmp_path: Path) -> None:
    path = tmp_path / "vocabularies.txt"
    vocabularies = [Vocabulary.create("false, wrong", "falsch"), Vocabulary.create("door", "Tür")]

    write_vocabulary_file(path, vocabularies)

    assert read_vocabulary_file(path).vocabularies == vocabularies


def test_read_ignores_utf8_byte_order_mark(tmp_path: Path) -> None:
    path = tmp_path / "vocabularies.txt"
    path.write_bytes("﻿door:Tür\n".encode())

    assert read_vocabulary_file(path).vocabularies[0].english == ("door",)
