import pytest

from vocabulary_trainer.models import InvalidVocabularyError, Statistic, Vocabulary, normalize_text


def test_normalize_text_trims_and_collapses_whitespace() -> None:
    assert normalize_text("  ice \t  cream \n") == "ice cream"


def test_create_from_comma_separated_string() -> None:
    vocabulary = Vocabulary.create(" false ,wrong,  ", "  falsch ")

    assert vocabulary.english == ("false", "wrong")
    assert vocabulary.german == "falsch"
    assert vocabulary.id is None
    assert not vocabulary.is_wrong


def test_create_from_iterable_removes_duplicates_ignoring_case() -> None:
    vocabulary = Vocabulary.create(["Test", "exam", "test"], "Test")

    assert vocabulary.english == ("Test", "exam")


@pytest.mark.parametrize(
    ("english", "german"),
    [("", "Tür"), (" , ,", "Tür"), ("door", ""), ("door", "   "), ("door:gate", "Tür")],
)
def test_create_rejects_invalid_input(english: str, german: str) -> None:
    with pytest.raises(InvalidVocabularyError):
        Vocabulary.create(english, german)


def test_english_text_joins_translations() -> None:
    assert Vocabulary.create("false,wrong", "falsch").english_text == "false, wrong"


def test_identity_key_ignores_case_and_order() -> None:
    first = Vocabulary.create("False, wrong", "Falsch")
    second = Vocabulary.create("wrong, false", "falsch")
    different = Vocabulary.create("wrong", "falsch")

    assert first.identity_key == second.identity_key
    assert first.identity_key != different.identity_key


@pytest.mark.parametrize("answer", ["wrong", "false", "  FALSE ", "Wrong"])
def test_accepts_any_translation_ignoring_case_and_whitespace(answer: str) -> None:
    assert Vocabulary.create("false, wrong", "falsch").accepts(answer)


def test_accepts_respects_case_sensitivity() -> None:
    vocabulary = Vocabulary.create("London", "London")

    assert vocabulary.accepts("London", case_sensitive=True)
    assert not vocabulary.accepts("london", case_sensitive=True)


def test_accepts_canonically_equivalent_accents() -> None:
    vocabulary = Vocabulary.create("café", "Kaffeehaus")

    assert vocabulary.accepts("cafe\u0301", case_sensitive=True)
    assert vocabulary.accepts("CAFE\u0301")
    assert not vocabulary.accepts("CAFE\u0301", case_sensitive=True)
    assert not vocabulary.accepts("cafe")


def test_accepts_rejects_wrong_answer() -> None:
    assert not Vocabulary.create("door", "Tür").accepts("window")


def test_statistic_label() -> None:
    assert Statistic.LEARNED_WRONG_VOCABULARIES.label == "Learned wrong vocabularies"
