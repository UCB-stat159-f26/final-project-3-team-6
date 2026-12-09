"""Tests for loading the Berkeley Police Beats CSV."""

import csv

import pytest

from bpd.beats import audit_measurements, load_beats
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


def test_audit_measurements_reports_missing_and_distinct_counts():
    """Verify the measurement counts in the committed Police Beats CSV."""
    beats = load_beats(DATA_RAW / "Police_Beats.csv")
    audit = audit_measurements(beats).set_index("field")

    assert audit["missing"].to_dict() == {
        "area_sq_mi": 10,
        "length_mi": 10,
        "shape_area": 0,
        "shape_length": 0,
    }
    assert audit["distinct_present"].to_dict() == {
        "area_sq_mi": 1,
        "length_mi": 1,
        "shape_area": 14,
        "shape_length": 14,
    }
