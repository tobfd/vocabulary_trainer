"""Loading and validating the user configuration file (``config.yaml``)."""

from __future__ import annotations

import dataclasses
import logging
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, get_type_hints

import yaml

logger = logging.getLogger(__name__)

DEFAULT_THEME = "bootstrap-dark"


@dataclass(frozen=True, slots=True)
class AppConfig:
    """Settings of the application windows."""

    theme: str = DEFAULT_THEME
    max_vocab_list_display: int = field(default=10, metadata={"min": 1})
    can_resize_main_window: bool = False


@dataclass(frozen=True, slots=True)
class LearningConfig:
    """Settings of a learning session."""

    show_correct_messagebox: bool = False
    show_solution_after_wrong: bool = True
    show_stats: bool = True
    randomize_order: bool = True
    max_wrong_attempts: int = field(default=1, metadata={"min": 1})
    learning_session_length: int = field(default=0, metadata={"min": 0})
    case_sensitive: bool = False


@dataclass(frozen=True, slots=True)
class Config:
    """The complete user configuration."""

    app: AppConfig = field(default_factory=AppConfig)
    learning: LearningConfig = field(default_factory=LearningConfig)


DEFAULT_CONFIG_TEMPLATE = f"""\
# Settings of the Vocabulary Trainer. Restart the application after changing them.
# Invalid values are ignored and replaced by their default.

app:
  # The color theme. Available themes: bootstrap, catppuccin, dracula, everforest,
  # gruvbox, minty, nord, one, pulse, pydata, sandstone, solarized, tokyo-night,
  # united and vapor, each with a '-light' and a '-dark' variant.
  theme: {DEFAULT_THEME}
  # Number of rows the vocabulary list shows at once (at least 1).
  max_vocab_list_display: 10
  # Whether the main window can be resized.
  can_resize_main_window: false

learning:
  # Show a message box after every correct answer.
  show_correct_messagebox: false
  # Show the correct solution after a wrong answer.
  show_solution_after_wrong: true
  # Show the number of correct and wrong answers after a learning session.
  show_stats: true
  # Ask the vocabularies in random order instead of the order they were added.
  randomize_order: true
  # Number of attempts per vocabulary before it counts as wrong (at least 1).
  max_wrong_attempts: 1
  # Number of vocabularies per learning session. 0 means all vocabularies.
  learning_session_length: 0
  # Whether upper and lower case must match exactly.
  case_sensitive: false
"""


def load_config(path: Path) -> Config:
    """Load the configuration from ``path``.

    A commented default file is created if none exists yet. The application never fails
    because of the configuration: unreadable files, unknown keys and invalid values
    are logged and replaced by their defaults.
    """
    if not path.exists():
        logger.info("Creating default configuration file %s", path)
        try:
            path.write_text(DEFAULT_CONFIG_TEMPLATE, encoding="utf-8")
        except OSError:
            logger.warning("Could not create configuration file %s", path, exc_info=True)
        return Config()

    try:
        raw = yaml.safe_load(path.read_text(encoding="utf-8"))
    except (OSError, UnicodeDecodeError, yaml.YAMLError):
        logger.warning("Could not read %s, using the default settings", path, exc_info=True)
        return Config()
    return parse_config(raw)


def parse_config(raw: object) -> Config:
    """Build a :class:`Config` from parsed YAML data, falling back to defaults."""
    sections = _as_mapping(raw, "configuration")
    _warn_unknown_keys(sections, Config, "configuration")
    return Config(
        app=_parse_section(sections.get("app"), AppConfig, "app"),
        learning=_parse_section(sections.get("learning"), LearningConfig, "learning"),
    )


def _parse_section[T](raw: object, section_type: type[T], name: str) -> T:
    values = _as_mapping(raw, name)
    _warn_unknown_keys(values, section_type, name)
    hints = get_type_hints(section_type)
    accepted: dict[str, Any] = {}
    for setting in dataclasses.fields(section_type):  # type: ignore[arg-type]
        if setting.name not in values:
            continue
        value = values[setting.name]
        key = f"{name}.{setting.name}"
        error = _validate(value, hints[setting.name], setting.metadata)
        if error is None:
            accepted[setting.name] = value
        else:
            logger.warning("Ignoring invalid setting %s=%r: %s", key, value, error)
    return section_type(**accepted)


def _validate(value: object, expected_type: type, metadata: Any) -> str | None:
    """Return why ``value`` is invalid for a setting, or ``None`` if it is valid."""
    # bool is a subclass of int, but `true` is not a valid number of attempts.
    if not isinstance(value, expected_type) or (expected_type is int and isinstance(value, bool)):
        return f"expected a value of type {expected_type.__name__}"
    minimum = metadata.get("min")
    if minimum is not None and isinstance(value, int) and value < minimum:
        return f"must be at least {minimum}"
    if isinstance(value, str) and not value.strip():
        return "must not be empty"
    return None


def _as_mapping(raw: object, name: str) -> dict[str, object]:
    if raw is None:
        return {}
    if not isinstance(raw, dict):
        logger.warning("Ignoring %s: expected a mapping, got %r", name, raw)
        return {}
    return {str(key): value for key, value in raw.items()}


def _warn_unknown_keys(values: dict[str, object], section_type: type, name: str) -> None:
    known = {setting.name for setting in dataclasses.fields(section_type)}
    for key in values.keys() - known:
        logger.warning("Ignoring unknown setting %s.%s", name, key)
