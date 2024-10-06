from dataclasses import dataclass
from enum import Enum
from typing import Literal


class VocabularyType(Enum):
    Normal = 0
    Wrong = 1


@dataclass
class Vocabulary:

    english: list[str] | str
    german: str
    id: int | None = None
    vocabulary_type: VocabularyType = VocabularyType.Normal

    def is_wrong(self) -> bool:
        return False if self.vocabulary_type == VocabularyType.Normal else True

    def get_english_max_length(self) -> int:
        return len(f"{", ".join(self.english)} - {self.german}")

    def exists(self, vocabularies: list) -> bool:
        for vocabulary in vocabularies:
            if {w.strip() for w in self.english.split(",")} == set(
                vocabulary.english
            ) and vocabulary.german == self.german:
                return True
        return False


Stats = Literal[
    "correct_answers",
    "wrong_answers",
    "learned_wrong_vocabularies",
    "imported_vocabularies",
    "manually_added_vocabularies",
]
