import random

import pytest

from vocabulary_trainer.config import LearningConfig
from vocabulary_trainer.database import VocabularyRepository
from vocabulary_trainer.models import Statistic, Vocabulary
from vocabulary_trainer.session import AnswerResult, LearningMode, LearningSession

IN_ORDER = LearningConfig(randomize_order=False)


def _answer_all_correctly(session: LearningSession) -> None:
    while session.current is not None:
        session.submit(session.current.english[0])


def test_empty_session_is_finished(repository: VocabularyRepository) -> None:
    session = LearningSession(repository, LearningMode.ALL, IN_ORDER)

    assert session.is_finished
    assert session.total == 0
    with pytest.raises(RuntimeError):
        session.submit("anything")


def test_asks_all_vocabularies_in_order(filled_repository: VocabularyRepository) -> None:
    session = LearningSession(filled_repository, LearningMode.ALL, IN_ORDER)
    asked = []
    while session.current is not None:
        asked.append(session.current.german)
        assert session.position == len(asked)
        session.submit(session.current.english[-1])

    assert asked == ["Tür", "falsch", "Hallo"]
    assert session.correct_count == 3
    assert session.wrong_count == 0
    assert filled_repository.get_statistics()[Statistic.CORRECT_ANSWERS] == 3


def test_random_order_uses_given_generator(filled_repository: VocabularyRepository) -> None:
    def order(seed: int) -> list[str]:
        session = LearningSession(
            filled_repository,
            LearningMode.ALL,
            LearningConfig(),
            rng=random.Random(seed),  # noqa: S311
        )
        germans = []
        while session.current is not None:
            germans.append(session.current.german)
            session.submit(session.current.english[0])
        return germans

    assert order(1) == order(1)
    assert sorted(order(1)) == ["Hallo", "Tür", "falsch"]


def test_wrong_answer_marks_vocabulary_as_wrong(filled_repository: VocabularyRepository) -> None:
    session = LearningSession(filled_repository, LearningMode.ALL, IN_ORDER)

    feedback = session.submit("gate")

    assert feedback.result is AnswerResult.WRONG
    assert feedback.vocabulary.german == "Tür"
    assert session.current is not None
    assert session.current.german == "falsch"
    assert session.wrong_count == 1
    assert [v.german for v in filled_repository.list_vocabularies(only_wrong=True)] == ["Tür"]
    assert filled_repository.get_statistics()[Statistic.WRONG_ANSWERS] == 1


def test_retries_until_attempts_are_used_up(filled_repository: VocabularyRepository) -> None:
    session = LearningSession(
        filled_repository,
        LearningMode.ALL,
        LearningConfig(randomize_order=False, max_wrong_attempts=3),
    )

    first = session.submit("gate")
    second = session.submit("portal")
    third = session.submit("entrance")

    assert (first.result, first.attempts_left) == (AnswerResult.RETRY, 2)
    assert (second.result, second.attempts_left) == (AnswerResult.RETRY, 1)
    assert third.result is AnswerResult.WRONG
    assert session.wrong_count == 1


def test_correct_answer_after_retry_counts_as_correct(
    filled_repository: VocabularyRepository,
) -> None:
    session = LearningSession(
        filled_repository,
        LearningMode.ALL,
        LearningConfig(randomize_order=False, max_wrong_attempts=2),
    )

    assert session.submit("gate").result is AnswerResult.RETRY
    assert session.submit("door").result is AnswerResult.CORRECT
    # The next vocabulary has all attempts again.
    assert session.attempts_left == 2
    assert session.correct_count == 1


def test_session_length_limits_the_number_of_vocabularies(
    filled_repository: VocabularyRepository,
) -> None:
    settings = LearningConfig(randomize_order=False, learning_session_length=2)

    for _ in range(2):  # Every session starts fresh, independent of earlier ones.
        session = LearningSession(filled_repository, LearningMode.ALL, settings)
        assert session.total == 2
        _answer_all_correctly(session)
        assert session.correct_count == 2


def test_session_length_larger_than_vocabulary_count(
    filled_repository: VocabularyRepository,
) -> None:
    settings = LearningConfig(randomize_order=False, learning_session_length=10)

    assert LearningSession(filled_repository, LearningMode.ALL, settings).total == 3


def test_wrong_mode_only_asks_wrong_vocabularies_and_clears_them(
    filled_repository: VocabularyRepository,
) -> None:
    LearningSession(filled_repository, LearningMode.ALL, IN_ORDER).submit("gate")

    session = LearningSession(filled_repository, LearningMode.WRONG, IN_ORDER)
    assert session.total == 1
    assert session.submit("door").result is AnswerResult.CORRECT

    assert filled_repository.list_vocabularies(only_wrong=True) == []
    statistics = filled_repository.get_statistics()
    assert statistics[Statistic.LEARNED_WRONG_VOCABULARIES] == 1
    assert statistics[Statistic.CORRECT_ANSWERS] == 0


def test_wrong_answer_in_wrong_mode_keeps_mark(filled_repository: VocabularyRepository) -> None:
    LearningSession(filled_repository, LearningMode.ALL, IN_ORDER).submit("gate")

    session = LearningSession(filled_repository, LearningMode.WRONG, IN_ORDER)
    assert session.submit("gate").result is AnswerResult.WRONG

    assert len(filled_repository.list_vocabularies(only_wrong=True)) == 1
    assert filled_repository.get_statistics()[Statistic.WRONG_ANSWERS] == 1


def test_normal_session_after_wrong_session_asks_all_vocabularies(
    filled_repository: VocabularyRepository,
) -> None:
    """Regression test: version 1.x kept learning only wrong vocabularies afterwards."""
    LearningSession(filled_repository, LearningMode.ALL, IN_ORDER).submit("gate")
    _answer_all_correctly(LearningSession(filled_repository, LearningMode.WRONG, IN_ORDER))

    assert LearningSession(filled_repository, LearningMode.ALL, IN_ORDER).total == 3


def test_case_sensitive_setting(repository: VocabularyRepository) -> None:
    repository.add_vocabulary(Vocabulary.create("London", "London"))
    session = LearningSession(
        repository, LearningMode.ALL, LearningConfig(case_sensitive=True, max_wrong_attempts=2)
    )

    assert session.submit("london").result is AnswerResult.RETRY
    assert session.submit("London").result is AnswerResult.CORRECT
