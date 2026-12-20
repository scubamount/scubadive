"""Build dist/scubadive-VERSION.pyz: the whole CLI in one file.

Run it with any Python 3.11 or newer, no install step:

    python3 scubadive.pyz doctor

The archive holds only the package (no tests, no caches) and has no
third-party dependencies, so it is the same file on macOS, Windows and Linux.
"""

from __future__ import annotations

import argparse
import shutil
import sys
import tempfile
import zipapp
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from scubadive import __version__  # noqa: E402


def build(out_dir: Path) -> Path:
    out_dir.mkdir(parents=True, exist_ok=True)
    target = out_dir / f"scubadive-{__version__}.pyz"
    with tempfile.TemporaryDirectory() as tmp:
        stage = Path(tmp) / "app"
        shutil.copytree(
            ROOT / "scubadive", stage / "scubadive",
            ignore=shutil.ignore_patterns("tests", "__pycache__", "*.pyc"),
        )
        zipapp.create_archive(
            stage, target, interpreter="/usr/bin/env python3",
            main="scubadive.cli:_pyz_main", compressed=True,
        )
    return target


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default=str(ROOT / "dist"))
    print(build(Path(ap.parse_args().out)))


if __name__ == "__main__":
    main()
