import os
import sqlite3

from models import Stats, Vocabulary, VocabularyType

LOCAL_APP_DATA: str = os.getenv("LOCALAPPDATA")
os.mkdir(f"{LOCAL_APP_DATA}\\tobfd") if not os.path.exists(f"{LOCAL_APP_DATA}\\tobfd") else None


class VocabularyDB:
    def __init__(self):
        self.connection = sqlite3.connect(f"{LOCAL_APP_DATA}\\tobfd\\vocabulary.db")
        self.cursor = self.connection.cursor()
        self.cursor.execute(
            "CREATE TABLE IF NOT EXISTS vocabularies (id INTEGER PRIMARY KEY, englisch TEXT, german TEXT, is_wrong INTEGER DEFAULT 0)"
        )
        self.connection.commit()

    def add_vocabulary(self, vocabulary: Vocabulary) -> None:
        self.cursor.execute(
            "INSERT OR IGNORE INTO vocabularies(englisch, german) VALUES (?, ?)",
            (vocabulary.english.strip(), vocabulary.german.strip()),
        )
        self.connection.commit()

    def update_is_wrong(self, vocabulary_id: int, is_wrong: bool) -> None:
        self.cursor.execute(
            "UPDATE vocabularies SET is_wrong = ? WHERE id = ?", (is_wrong, vocabulary_id)
        )
        self.connection.commit()

    def get_all_vocabularies(
        self, vocabulary_type: VocabularyType = VocabularyType.Normal
    ) -> list[Vocabulary]:
        return (
            [
                Vocabulary(
                    [v.strip() for v in vocabulary[1].split(",")],
                    vocabulary[2],
                    vocabulary[0],
                    vocabulary_type=(
                        VocabularyType.Normal if vocabulary[3] == 0 else VocabularyType.Wrong
                    ),
                )
                for vocabulary in self.cursor.execute(
                    "SELECT id, englisch, german, is_wrong FROM vocabularies"
                ).fetchall()
            ]
            if vocabulary_type == VocabularyType.Normal
            else [
                Vocabulary(
                    [v.strip() for v in vocabulary[1].split(",")],
                    vocabulary[2],
                    vocabulary[0],
                    vocabulary_type=(
                        VocabularyType.Normal if vocabulary[3] == 0 else VocabularyType.Wrong
                    ),
                )
                for vocabulary in self.cursor.execute(
                    "SELECT id, englisch, german, is_wrong FROM vocabularies WHERE is_wrong = 1"
                ).fetchall()
            ]
        )

    def delete_vocabulary(self, vocabulary: Vocabulary) -> Vocabulary:
        self.cursor.execute("DELETE FROM vocabularies WHERE id = ?", (vocabulary.id,))
        self.connection.commit()
        return vocabulary

    def close(self):
        self.connection.close()


class StatisticsDB:
    def __init__(self):
        self.connection = sqlite3.connect(f"{LOCAL_APP_DATA}\\tobfd\\statistics.db")
        self.cursor = self.connection.cursor()
        self.cursor.execute(
            "CREATE TABLE IF NOT EXISTS statistics (correct_answers INTEGER DEFAULT 0, wrong_answers INTEGER DEFAULT 0, learned_wrong_vocabularies INTEGER DEFAULT 0, imported_vocabularies INTEGER DEFAULT 0, manually_added_vocabularies INTEGER DEFAULT 0)"
        )
        self.connection.commit()
        if self.cursor.execute("SELECT COUNT(*) FROM statistics").fetchone()[0] == 0:
            self.cursor.execute("INSERT INTO statistics DEFAULT VALUES;")
            self.connection.commit()

    def get_statistics(self):
        return self.cursor.execute("SELECT * FROM statistics").fetchall()[0]

    def update_stats(self, stat: Stats):
        self.cursor.execute(f"UPDATE statistics SET {stat} = {stat} + 1")
        self.connection.commit()
