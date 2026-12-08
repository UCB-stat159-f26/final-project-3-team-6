"""Tests for loading the Berkeley Police Beats CSV."""

import csv

import pytest

from bpd.beats import load_beats
from bpd.paths import DATA_RAW


def test_load_beats_preserves_sectors_and_missing_mileage():
    """Check that the real CSV yields all 14 sectors and retains blanks."""
    beats = load_beats(DATA_RAW / "Police_Beats.csv")

    assert beats["sector"].tolist() == list(range(1, 15))
    assert beats["area_sq_mi"].isna().sum() == 10
    assert beats["length_mi"].isna().sum() == 10


def test_load_beats_reports_missing_column(tmp_path):
    """Check that a CSV missing Shape__Length produces a clear error."""
    source = DATA_RAW / "Police_Beats.csv"
    incomplete = tmp_path / "incomplete_beats.csv"

    with source.open(encoding="utf-8-sig", newline="") as original:
        reader = csv.DictReader(original)
        columns = [column for column in reader.fieldnames if column != "Shape__Length"]

        with incomplete.open("w", encoding="utf-8", newline="") as output:
            writer = csv.DictWriter(output, fieldnames=columns, extrasaction="ignore")
            writer.writeheader()
            writer.writerows(reader)

    with pytest.raises(ValueError, match=r"Missing Police Beats columns:.*Shape__Length"):
        load_beats(incomplete)
