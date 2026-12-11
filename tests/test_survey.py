"""Tests for bpd.survey."""

import pandas as pd
import pytest

from bpd.survey import clean_survey, explode_concerns


def raw_reports(*overrides):
    """Build survey rows with the layer's field names and optional answers blank."""
    fields = {
        "CreationDate": pd.Timestamp("2026-07-01 06:30", tz="UTC").value // 10**6,
        "what_date_and_time_did_this_occ": None,
        "field_28": None,
        "what_type_of_traffic_related_co": "Speeding",
        "period_of_time_when_this_most_f": None,
        "field_34": None,
        "outcome_of_response": None,
    }
    return pd.DataFrame([
        {**fields, "objectid": i, **answers} for i, answers in enumerate(overrides, start=1)
    ])


@pytest.mark.parametrize(
    "concerns, periods",
    [
        ("Speeding,Not_stopping_for_Pedestrian,other", "10am_-_1pm,2pm_-_5pm,10pm_-_1am"),
        ("Excessive_speeding,Failure_to_yield_to_pedestrians,other",
         "_Late_morning_(9am_-_12pm),Early_afternoon_(12pm_-_3pm),Night_(9pm_-_12am)"),
    ],
    ids=["original form", "revised form"],
)
def test_clean_survey_merges_form_choices(concerns, periods):
    """Check that matching concerns and overlapping time choices have consistent labels."""
    report = clean_survey(raw_reports({
        "what_type_of_traffic_related_co": concerns,
        "period_of_time_when_this_most_f": periods,
    })).iloc[0]

    assert report["concerns"] == "Speeding,Failure to yield to pedestrians,Other"
    assert report["time_periods"] == "Late morning or afternoon,Night or early morning"


def test_clean_survey_preserves_response_status():
    """Keep an unanswered response field unknown, even if another field records citations."""
    raw = raw_reports(*(
        {"field_34": answer, "outcome_of_response": "7 Citations"}
        for answer in ["Yes", "Responded", "No", None]
    ))
    expected = pd.Series([True, True, False, pd.NA], name="official_response", dtype="boolean")
    pd.testing.assert_series_equal(clean_survey(raw)["official_response"], expected)


def test_clean_survey_reads_only_explicit_citation_counts():
    """Distinguish a recorded zero from an unspecified count or a missing outcome."""
    outcomes = ["24 citations issued", "7 Citations", "0 Citations Issued", "Citation(s)_issued", None]
    raw = raw_reports(*({"outcome_of_response": value} for value in outcomes))
    expected = pd.Series([24, 7, 0, pd.NA, pd.NA], name="citations", dtype="Int64")
    pd.testing.assert_series_equal(clean_survey(raw)["citations"], expected)


def test_clean_survey_keeps_reports_with_missing_answers():
    """Keep the report and its local submission date when optional answers are missing."""
    raw = raw_reports({"what_type_of_traffic_related_co": None}, {})
    reports = clean_survey(raw)

    assert reports["report_id"].tolist() == [1, 2]
    submitted = reports.loc[0, "submitted"]
    assert str(submitted.tz) == "America/Los_Angeles"
    assert submitted == pd.Timestamp("2026-06-30 23:30", tz="America/Los_Angeles")
    assert reports.loc[0, ["observed", "response_date", "concerns", "time_periods"]].isna().all()


def test_explode_concerns_counts_each_selection_once_per_report():
    """Keep shared concerns on separate reports and count repeats only once within a report."""
    reports = pd.DataFrame({
        "report_id": [17, 42],
        "concerns": ["Speeding", "Speeding, Reckless driving, Speeding"],
        "official_response": [True, False],
    })
    expected = pd.DataFrame({
        "report_id": [17, 42, 42],
        "concern": pd.Series(["Speeding", "Speeding", "Reckless driving"], dtype="string"),
    })

    pd.testing.assert_frame_equal(explode_concerns(reports), expected)


def test_explode_concerns_skips_unanswered_choices():
    """Drop missing and blank choices while keeping a resident's explicit Other selection."""
    reports = pd.DataFrame({
        "report_id": [8, 15, 29, 30],
        "concerns": [pd.NA, "", " , ", ", Other, "],
    })
    pairs = explode_concerns(reports)

    assert pairs["report_id"].tolist() == [30]
    assert pairs["concern"].tolist() == ["Other"]
