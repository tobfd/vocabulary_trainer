from pathlib import Path

import pytest

from vocabulary_trainer import __version__, paths
from vocabulary_trainer.__main__ import parse_args


@pytest.mark.parametrize("flag", ["-first", "--first-run"])
def test_first_run_flag(flag: str) -> None:
    assert parse_args([flag]).first_run


def test_defaults() -> None:
    args = parse_args([])

    assert not args.first_run
    assert not args.debug
    assert not args.smoke_test
    assert args.unknown == []


def test_unknown_arguments_are_collected_instead_of_failing() -> None:
    assert parse_args(["--debug", "--something"]).unknown == ["--something"]


def test_version(capsys: pytest.CaptureFixture[str]) -> None:
    with pytest.raises(SystemExit):
        parse_args(["--version"])

    assert __version__ in capsys.readouterr().out


def test_data_dir_can_be_overridden(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    target = tmp_path / "data"
    monkeypatch.setenv(paths.DATA_DIR_ENV_VAR, str(target))

    assert paths.data_dir() == target
    assert target.is_dir()


def test_bundled_icon_is_found() -> None:
    icon = paths.find_asset("logo.png")

    assert icon is not None
    assert icon.is_file()
    assert paths.find_asset("missing.png") is None
