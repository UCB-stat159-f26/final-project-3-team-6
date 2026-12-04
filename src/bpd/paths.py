"""Absolute paths to the repository's data and figure folders.

Notebooks live in nested folders, so import these instead of writing
relative paths like ``../../data``.
"""

from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
DATA_RAW = ROOT / "data" / "raw"
DATA_PROCESSED = ROOT / "data" / "processed"
FIGURES = ROOT / "figures"
