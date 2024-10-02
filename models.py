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
    englisch: str
        The english word.
    german: str
        The german word.
    id: int | None = None
        The ID of the vocabulary.
    """
    english: list[str] | str
    german: str
    id: int | None = None
    vocabulary_type: VocabularyType = VocabularyType.Normal

    def is_wrong(self) -> bool:
        return False if self.vocabulary_type == VocabularyType.Normal else True

    def get_english_max_length(self) -> int:
        return len(f"{", ".join(self.english)} - {self.german}")
