# PyInstaller build of the Windows application. Run from the repository root:
#
#     pyinstaller installer/vocabulary_trainer.spec
#
# The result is a folder dist/Vocabulary-Trainer containing Vocabulary-Trainer.exe.
# PyInstaller provides Analysis, PYZ, EXE, COLLECT and SPECPATH when it runs this file.

from pathlib import Path

ROOT = Path(SPECPATH).parent
NAME = "Vocabulary-Trainer"

analysis = Analysis(
    [str(ROOT / "main.py")],
    pathex=[str(ROOT)],
    datas=[(str(ROOT / "img"), "img")],
    # ttkbootstrap draws its widget images with Pillow, which loads this module lazily.
    hiddenimports=["PIL._tkinter_finder"],
    excludes=["pytest", "mypy", "ruff"],
    noarchive=False,
)
pyz = PYZ(analysis.pure)
exe = EXE(
    pyz,
    analysis.scripts,
    [],
    exclude_binaries=True,
    name=NAME,
    icon=str(ROOT / "img" / "logo.ico"),
    console=False,
    upx=False,
)
coll = COLLECT(exe, analysis.binaries, analysis.datas, name=NAME, upx=False)
