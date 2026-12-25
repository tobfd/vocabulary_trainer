import logging
from pathlib import Path

import pytest
import yaml

from vocabulary_trainer.config import (
    DEFAULT_CONFIG_TEMPLATE,
    AppConfig,
    Config,
    LearningConfig,
    load_config,
    parse_config,
)


def test_template_matches_defaults() -> None:
    assert parse_config(yaml.safe_load(DEFAULT_CONFIG_TEMPLATE)) == Config()


def test_missing_file_is_created_with_template(tmp_path: Path) -> None:
    path = tmp_path / "config.yaml"

    assert load_config(path) == Config()
    assert path.read_text(encoding="utf-8") == DEFAULT_CONFIG_TEMPLATE


@pytest.mark.parametrize("content", ["", "# only a comment\n", "just a string", "[1, 2]"])
def test_empty_or_malformed_file_uses_defaults(tmp_path: Path, content: str) -> None:
    path = tmp_path / "config.yaml"
    path.write_text(content, encoding="utf-8")

    assert load_config(path) == Config()


def test_invalid_yaml_uses_defaults(tmp_path: Path) -> None:
    path = tmp_path / "config.yaml"
    path.write_text("app: [unclosed", encoding="utf-8")

    assert load_config(path) == Config()


def test_partial_config_is_merged_with_defaults() -> None:
    config = parse_config({"learning": {"max_wrong_attempts": 3, "case_sensitive": True}})

    assert config.app == AppConfig()
    assert config.learning == LearningConfig(max_wrong_attempts=3, case_sensitive=True)


def test_config_of_version_1_is_accepted() -> None:
    config = parse_config(
        {
            "app": {"theme": "darkly", "max_vocab_list_display": 5, "show_credits": True},
            "learning": {"learning_session_length": 20},
        }
    )

    assert config.app.theme == "darkly"
    assert config.app.max_vocab_list_display == 5
    assert config.learning.learning_session_length == 20


@pytest.mark.parametrize(
    ("section", "key", "value"),
    [
        ("learning", "max_wrong_attempts", 0),
        ("learning", "max_wrong_attempts", "three"),
        ("learning", "max_wrong_attempts", True),
        ("learning", "learning_session_length", -1),
        ("learning", "case_sensitive", "yes please"),
        ("app", "max_vocab_list_display", 2.5),
        ("app", "theme", "  "),
        ("app", "theme", None),
    ],
)
def test_invalid_values_fall_back_to_defaults(
    section: str, key: str, value: object, caplog: pytest.LogCaptureFixture
) -> None:
    with caplog.at_level(logging.WARNING):
        config = parse_config({section: {key: value}})

    assert config == Config()
    assert key in caplog.text


def test_unknown_keys_are_reported(caplog: pytest.LogCaptureFixture) -> None:
    with caplog.at_level(logging.WARNING):
        config = parse_config({"app": {"colour": "red"}, "extra": {}})

    assert config == Config()
    assert "app.colour" in caplog.text
    assert "extra" in caplog.text
