from collections.abc import Iterator

import pytest

from vocabulary_trainer.database import VocabularyRepository
from vocabulary_trainer.models import Vocabulary


@pytest.fixture
def repository() -> Iterator[VocabularyRepository]:
    with VocabularyRepository(":memory:") as repository:
        yield repository


@pytest.fixture
def filled_repository(repository: VocabularyRepository) -> VocabularyRepository:
    repository.add_vocabularies(
        [
            Vocabulary.create("door", "Tür"),
            Vocabulary.create("false, wrong", "falsch"),
            Vocabulary.create("hello", "Hallo"),
        ]
    )
    return repository
