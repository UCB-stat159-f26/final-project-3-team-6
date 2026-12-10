"""Tests for bpd.calls."""

import pandas as pd
import pytest

from bpd.calls import clean_calls, flag_dispositions


def utc_ms(moment):
    """Convert a UTC time string to the layer's epoch-millisecond format."""
    return int(pd.Timestamp(moment, tz="UTC").timestamp() * 1000)


TYPICAL = {
    "Call_Type": "CFS 415 - Disturbance",
    "Source": "Telephone",
    "Priority": "Level 2",
    "Dispositions": "MDT Narrative Only",
}
START = utc_ms("2023-05-01")


def raw_calls(*overrides):
    """Build raw records one minute apart, each starting from TYPICAL values."""
    return pd.DataFrame([
        {**TYPICAL, "Incident_Number": f"2023-{i:08d}", "CreateDatetime": START + i * 60_000, **override}
        for i, override in enumerate(overrides)
    ])


@pytest.mark.parametrize(
    "utc, local, year, month",
    [
        ("2021-01-01 07:30", "2020-12-31 23:30", 2020, "2020-12"),
        ("2024-07-01 06:30", "2024-06-30 23:30", 2024, "2024-06"),
    ],
    ids=["standard time", "daylight saving time"],
)
def test_clean_calls_converts_to_berkeley_time(utc, local, year, month):
    """Check that a late-night call lands on the right local day, month, and year."""
    call = clean_calls(raw_calls({"CreateDatetime": utc_ms(utc)})).iloc[0]

    assert call["created"] == pd.Timestamp(local, tz="America/Los_Angeles")
    assert (call["year"], call["month"]) == (year, month)


def test_clean_calls_drops_undated_and_repeated_calls():
    """Check that undated and duplicate incidents disappear and the rest are time-ordered."""
    calls = clean_calls(raw_calls(
        {"Incident_Number": "A", "CreateDatetime": utc_ms("2022-03-01 12:00")},
        {"Incident_Number": "B", "CreateDatetime": None},
        {"Incident_Number": "A", "CreateDatetime": utc_ms("2022-03-01 12:00")},
        {"Incident_Number": "C", "CreateDatetime": utc_ms("2022-01-01 12:00")},
    ))

    assert calls["incident_number"].tolist() == ["C", "A"]


def test_clean_calls_splits_irregular_call_labels():
    """Check labels with spaced codes, no CFS prefix, or no description at all."""
    labels = [
        "CFS 415E - Noise Disturbance",
        "CFS 530 5 - Identity Theft",
        "VREL - Vehicle Release",
        "A4TECH",
    ]
    calls = clean_calls(raw_calls(*({"Call_Type": label} for label in labels)))

    expected = pd.DataFrame({
        "call_code": ["415E", "530 5", "VREL", None],
        "call_type": ["Noise Disturbance", "Identity Theft", "Vehicle Release", "A4TECH"],
    })
    pd.testing.assert_frame_equal(calls[["call_code", "call_type"]], expected, check_dtype=False)


def test_clean_calls_blanks_priority_without_a_level():
    """Check that "Level " with nothing after it becomes missing, not an empty string."""
    priorities = ["Level 2", "Level 1F", "Level "]
    calls = clean_calls(raw_calls(*({"Priority": level} for level in priorities)))

    pd.testing.assert_series_equal(
        calls["priority"], pd.Series(["2", "1F", None], name="priority"), check_dtype=False
    )


@pytest.mark.parametrize(
    "dispositions, mental_health, homeless",
    [
        ("Mental Health", True, False),
        ("Homeless, MDT Narrative Only, Mental Health", True, True),
        ("Homeless ,Mental Health", True, True),
        ("Homeless Shelter Referral", False, False),
        (None, False, False),
    ],
    ids=["single label", "among other labels", "uneven spacing", "longer label", "no disposition"],
)
def test_flag_dispositions_matches_whole_labels(dispositions, mental_health, homeless):
    """Check the default flags against one call's disposition string."""
    calls = pd.DataFrame({"dispositions": pd.Series([dispositions], dtype="string")})
    call = flag_dispositions(calls).iloc[0]

    assert (call["mental_health"], call["homeless"]) == (mental_health, homeless)


def test_flag_dispositions_accepts_custom_labels():
    """Check custom flags including a label that never appears without touching the input."""
    calls = pd.DataFrame({
        "incident_number": ["A", "B"],
        "dispositions": ["RIPA", "Arrest only (no Case)"],
    })

    flagged = flag_dispositions(calls, {"ripa": "RIPA", "fire": "Fire Incident"})

    assert flagged.columns.tolist() == ["incident_number", "dispositions", "ripa", "fire"]
    assert flagged["ripa"].tolist() == [True, False]
    assert not flagged["fire"].any()
    assert "ripa" not in calls
