# Vocabulary Trainer

[![CI](https://github.com/tobfd/vocabulary_trainer/actions/workflows/ci.yml/badge.svg)](https://github.com/tobfd/vocabulary_trainer/actions/workflows/ci.yml)
[![Build](https://github.com/tobfd/vocabulary_trainer/actions/workflows/build.yml/badge.svg)](https://github.com/tobfd/vocabulary_trainer/actions/workflows/build.yml)
[![License: MIT](https://img.shields.io/badge/license-MIT-blue.svg)](LICENSE)

Simple, minimalistic, and practical trainer for German → English vocabulary.

![Start Screen](.github/start_screen.png)

## Features

- Add, remove, import and export vocabularies, with several English translations per word
- Learn all vocabularies or only the ones you got wrong
- Several attempts per word, case-insensitive answers and limited session lengths (configurable)
- Statistics of all your sessions
- 30 light and dark themes

## Installation

### Portable (recommended)

1. Download the latest [Vocabulary-Trainer.zip](https://github.com/tobfd/vocabulary_trainer/releases/latest/download/Vocabulary-Trainer.zip)
2. Extract the `.zip` file
3. Run `Vocabulary-Trainer.exe`

### Installer

1. Download the latest [setup.exe](https://github.com/tobfd/vocabulary_trainer/releases/latest/download/setup.exe)
2. Run `setup.exe` and follow the instructions (no admin rights needed)

### From source

Requires Python 3.12 or newer with Tkinter (included in the Windows and macOS installers from python.org;
on Debian/Ubuntu install `python3-tk`).

```bash
git clone https://github.com/tobfd/vocabulary_trainer.git
```

```bash
cd vocabulary_trainer
```

```bash
pip install .
```

```bash
vocabulary-trainer
```

Without installing, `python main.py` works as well after `pip install platformdirs pyyaml "ttkbootstrap>=2.2,<3"`.

Updating from version 1.x? Your vocabularies, statistics and settings are taken over automatically on the
first start.

## Usage

### Vocabularies

![Vocabularies](.github/vocabularies.png)

Click **Vocabularies** to manage your words.

- **Add:** Enter the English word and the German word and click **Add** or press <kbd>Enter</kbd>.
  Separate several English translations with commas, e.g. `false, wrong`. Duplicates are detected
  regardless of upper/lower case and the order of the translations.
- **Remove:** Select one or more rows (<kbd>Ctrl</kbd>/<kbd>Shift</kbd> + click) and click **Remove** or
  press <kbd>Del</kbd>.
- **Import:** Click **Import** and choose a `.txt` file with one vocabulary per line, the English
  translations first, then a colon and the German word:

  ```text
  false,wrong:falsch
  door:Tür
  hello:Hallo
  exam,test:Test
  window:Fenster
  ```

  Existing vocabularies and invalid lines are skipped; a summary tells you how many.
- **Export:** Click **Export** to save all vocabularies in the same format.

### Learn

![Learning](.github/learning.png)

- **Learn** asks all vocabularies.
- **Learn wrong vocabularies** only asks the ones you answered wrong. Answer them correctly to remove them
  from this list.

Type the English translation and press <kbd>Enter</kbd> or click **Submit**. Any of the translations is
accepted. Press <kbd>Esc</kbd> to stop the session.

### Statistics

![Statistics](.github/stats.png)

## Settings

The settings are stored in `config.yaml` in the data folder (see below). The file is created with
explanations on the first start. Restart the application after changing it. Invalid values are ignored and
replaced by their default.

| Setting                            | Default          | Description                                                        |
|------------------------------------|------------------|--------------------------------------------------------------------|
| `app.theme`                        | `bootstrap-dark` | Color theme: `bootstrap`, `catppuccin`, `dracula`, `everforest`, `gruvbox`, `minty`, `nord`, `one`, `pulse`, `pydata`, `sandstone`, `solarized`, `tokyo-night`, `united` or `vapor`, each with `-light` or `-dark` |
| `app.max_vocab_list_display`       | `10`             | Rows the vocabulary list shows at once                             |
| `app.can_resize_main_window`       | `false`          | Whether the main window can be resized                             |
| `learning.show_correct_messagebox` | `false`          | Show a message after every correct answer                          |
| `learning.show_solution_after_wrong` | `true`         | Show the correct solution after a wrong answer                     |
| `learning.show_stats`              | `true`           | Show the results at the end of a session                           |
| `learning.randomize_order`         | `true`           | Ask the vocabularies in random order                               |
| `learning.max_wrong_attempts`      | `1`              | Attempts per vocabulary before it counts as wrong                  |
| `learning.learning_session_length` | `0`              | Vocabularies per session; `0` means all                            |
| `learning.case_sensitive`          | `false`          | Whether upper and lower case must match                            |

### Data folder

| System  | Location                         |
|---------|----------------------------------|
| Windows | `%LOCALAPPDATA%\tobfd`           |
| macOS   | `~/Library/Application Support/tobfd` |
| Linux   | `~/.local/share/tobfd`           |

It contains the database (`vocabulary.db`), the settings (`config.yaml`) and a log file
(`vocabulary_trainer.log`). Set the environment variable `VOCABULARY_TRAINER_DATA_DIR` to use another
folder, e.g. on a USB stick. Start the application with `--debug` to log more details.

## Development

```bash
pip install -e ".[dev]"
```

```bash
pre-commit install
```

| Task              | Command                                           |
|-------------------|---------------------------------------------------|
| Run the tests     | `pytest` (add `--cov` for a coverage report)      |
| Lint and format   | `ruff check --fix .` and `ruff format .`          |
| Type check        | `mypy`                                            |
| All of the above  | `pre-commit run --all-files`                      |

The GUI tests are skipped automatically when no display is available. GitHub Actions runs all checks on
Windows and Linux for every pull request.

### Project structure

```text
vocabulary_trainer/
├── __main__.py        Command line entry point
├── models.py          Vocabulary and statistic types
├── database.py        SQLite storage and schema migrations
├── session.py         Logic of a learning session
├── transfer.py        Import and export of text files
├── config.py          Loading and validating config.yaml
├── paths.py           Data folder and assets
├── logging_config.py  Log file setup
└── ui/                Tkinter windows (ttkbootstrap)
tests/                 pytest test suite
installer/             PyInstaller spec and Inno Setup script
```

### Building the Windows version

GitHub Actions builds `Vocabulary-Trainer.zip` (portable) and `setup.exe` for every pull request and every
push to `master`: open the **Build** workflow run and download them under *Artifacts*. The build is
smoke-tested: the application is started and closed, and the installer is installed and uninstalled again.

To build locally on Windows, install [Inno Setup](https://jrsoftware.org/isinfo.php) and run:

```bash
pip install . pyinstaller
```

```bash
pyinstaller installer/vocabulary_trainer.spec --noconfirm
```

```bash
iscc /DAppVersion=2.0.0 installer\setup.iss
```

Both files are written to `dist/`.

### Publishing a release

1. Raise `__version__` in `vocabulary_trainer/__init__.py` and merge the change into `master`.
2. Tag the merge commit with the same version and push the tag:

   ```bash
   git tag 2.1.0
   ```

   ```bash
   git push origin 2.1.0
   ```

The **Build** workflow then creates the GitHub release with `Vocabulary-Trainer.zip` and `setup.exe`, so the
download links at the top of this page always point to the newest version.

## License

[MIT](LICENSE)
