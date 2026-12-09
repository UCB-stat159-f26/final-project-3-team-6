"""Tests for loading the Berkeley Police Beats CSV."""

import csv

import pandas as pd
import pytest

from bpd.beats import (
    area_shares,
    audit_measurements,
    leave_one_out_rank_agreement,
    load_beats,
    rank_shapes,
)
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


def test_area_shares_orders_largest_first_and_breaks_ties_by_sector():
    """Check percentages and tie ordering using a total area of 10."""
    beats = pd.DataFrame({
        "sector": [7, 2, 1],
        "shape_area": [2, 2, 6],
    })

    shares = area_shares(beats)

    assert shares["sector"].tolist() == [1, 2, 7]
    assert shares["area_share_pct"].tolist() == pytest.approx([60, 20, 20])


def test_rank_shapes_averages_ties_and_calculates_rank_gaps():
    """Check that tied areas receive average ranks and gaps keep their sign."""
    beats = pd.DataFrame({
        "sector": [1, 2, 3],
        "shape_area": [2, 5, 2],
        "shape_length": [5, 4, 3],
    })

    ranks = rank_shapes(beats)

    assert ranks["area_rank"].tolist() == [2.5, 1, 2.5]
    assert ranks["perimeter_rank"].tolist() == [1, 2, 3]
    assert ranks["rank_gap"].tolist() == [1.5, -1, -0.5]


def test_leave_one_out_rank_agreement_recalculates_ranks():
    """Check rank correlations after omitting each of four example beats."""
    beats = pd.DataFrame({
        "sector": [1, 2, 3, 4],
        "shape_area": [4, 3, 2, 1],
        "shape_length": [4, 2, 3, 1],
    })

    results = leave_one_out_rank_agreement(beats)

    assert results["omitted_sector"].tolist() == [1, 2, 3, 4]
    assert results["spearman_r"].tolist() == pytest.approx([0.5, 1, 1, 0.5])
