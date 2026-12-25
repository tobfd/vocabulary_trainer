"""The logic of a learning session, independent of the user interface."""

from __future__ import annotations

import random
from collections import deque
from dataclasses import dataclass
from enum import Enum, auto

from vocabulary_trainer.config import LearningConfig
from vocabulary_trainer.database import VocabularyRepository
from vocabulary_trainer.models import Statistic, Vocabulary


class LearningMode(Enum):
    """Which vocabularies a session asks for."""

    ALL = auto()
    """All vocabularies. Wrong answers mark a vocabulary as wrong."""

    WRONG = auto()
    """Only vocabularies marked as wrong. Correct answers remove the mark."""


class AnswerResult(Enum):
    """The outcome of a submitted answer."""

    CORRECT = auto()
    """The answer was correct; the session moved on to the next vocabulary."""

    RETRY = auto()
    """The answer was wrong, but there are attempts left for the same vocabulary."""

    WRONG = auto()
    """The answer was wrong and no attempts are left; the session moved on."""


@dataclass(frozen=True, slots=True)
class Feedback:
    """The result of :meth:`LearningSession.submit`."""

    result: AnswerResult
    vocabulary: Vocabulary
    attempts_left: int


class LearningSession:
    """Asks a fixed list of vocabularies one after another and records the results.

    Each session owns its complete state, so sessions cannot influence each other.

    Parameters
    ----------
    repository
        Where the vocabularies are read from and the results are stored.
    mode
        Which vocabularies to ask for.
    settings
        The learning settings from the configuration.
    rng
        The random number generator used to shuffle the vocabularies.
    """

    def __init__(
        self,
        repository: VocabularyRepository,
        mode: LearningMode,
        settings: LearningConfig,
        rng: random.Random | None = None,
    ) -> None:
        self._repository = repository
        self._mode = mode
        self._settings = settings

        vocabularies = repository.list_vocabularies(only_wrong=mode is LearningMode.WRONG)
        if settings.randomize_order:
            # The order only needs to look random, so a cryptographic generator is not needed.
            (rng or random.Random()).shuffle(vocabularies)  # noqa: S311
        if settings.learning_session_length > 0:
            vocabularies = vocabularies[: settings.learning_session_length]

        self._queue = deque(vocabularies)
        self._current: Vocabulary | None = self._queue.popleft() if self._queue else None
        self._attempts = 0
        self.total = len(vocabularies)
        """The number of vocabularies in this session."""
        self.correct_count = 0
        """The number of vocabularies answered correctly so far."""
        self.wrong_count = 0
        """The number of vocabularies answered wrong so far."""

    @property
    def mode(self) -> LearningMode:
        """Which vocabularies this session asks for."""
        return self._mode

    @property
    def current(self) -> Vocabulary | None:
        """The vocabulary that is currently asked, or ``None`` when the session is finished."""
        return self._current

    @property
    def is_finished(self) -> bool:
        """Whether all vocabularies of the session have been answered."""
        return self._current is None

    @property
    def position(self) -> int:
        """The 1-based number of the current vocabulary within the session."""
        return self.correct_count + self.wrong_count + (0 if self.is_finished else 1)

    @property
    def attempts_left(self) -> int:
        """How many more attempts there are for the current vocabulary."""
        return self._settings.max_wrong_attempts - self._attempts

    def submit(self, answer: str) -> Feedback:
        """Check an answer for the current vocabulary and record the result.

        Raises
        ------
        RuntimeError
            If the session is already finished.
        """
        vocabulary = self._current
        if vocabulary is None:
            raise RuntimeError("The learning session is already finished.")

        self._attempts += 1
        if vocabulary.accepts(answer, case_sensitive=self._settings.case_sensitive):
            self._record_correct(vocabulary)
            result = AnswerResult.CORRECT
        elif self.attempts_left > 0:
            return Feedback(AnswerResult.RETRY, vocabulary, self.attempts_left)
        else:
            self._record_wrong(vocabulary)
            result = AnswerResult.WRONG

        self._advance()
        return Feedback(result, vocabulary, attempts_left=0)

    def _record_correct(self, vocabulary: Vocabulary) -> None:
        self.correct_count += 1
        if self._mode is LearningMode.WRONG:
            self._set_wrong(vocabulary, is_wrong=False)
            self._repository.increment_statistic(Statistic.LEARNED_WRONG_VOCABULARIES)
        else:
            self._repository.increment_statistic(Statistic.CORRECT_ANSWERS)

    def _record_wrong(self, vocabulary: Vocabulary) -> None:
        self.wrong_count += 1
        if self._mode is LearningMode.ALL:
            self._set_wrong(vocabulary, is_wrong=True)
            self._repository.increment_statistic(Statistic.WRONG_ANSWERS)

    def _set_wrong(self, vocabulary: Vocabulary, *, is_wrong: bool) -> None:
        if vocabulary.id is not None:
            self._repository.set_wrong(vocabulary.id, is_wrong)

    def _advance(self) -> None:
        self._current = self._queue.popleft() if self._queue else None
        self._attempts = 0
