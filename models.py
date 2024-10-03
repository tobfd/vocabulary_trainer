from dataclasses import dataclass
from enum import Enum


class VocabularyType(Enum):
    Normal = 0
    Wrong = 1


@dataclass
class Vocabulary:
    """
     Parameters
    ----------
    englisch: list[str] | str
        The english word/s.
    german: str
        The german word.
    id: int | None = None
        The ID of the vocabulary.
    vocabulary_type: VocabularyType = VocabularyType.Normal.
    """

    english: list[str] | str
    german: str
    id: int | None = None
    vocabulary_type: VocabularyType = VocabularyType.Normal

    def is_wrong(self) -> bool:
        return False if self.vocabulary_type == VocabularyType.Normal else True

    def get_english_max_length(self) -> int:
        return len(f"{", ".join(self.english)} - {self.german}")

    def exists(self, vocabularies: list["Vocabulary"]) -> bool:
        for vocabulary in vocabularies:
            if self.english in vocabulary.english and vocabulary.german == self.german:
                return True
        return False
