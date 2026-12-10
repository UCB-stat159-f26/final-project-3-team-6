"""Functions for the Community Traffic Concern Survey dataset."""

import pandas as pd

CONCERNS = {
    "Speeding": "Speeding",
    "Excessive_speeding": "Speeding",
    "Not_stopping_for_Pedestrian": "Failure to yield to pedestrians",
    "Failure_to_yield_to_pedestrians": "Failure to yield to pedestrians",
    "Disregard_Traffic_Control_Devic": "Ignoring traffic signs or signals",
    "Ignoring_traffic_signals_or_sig": "Ignoring traffic signs or signals",
    "Reckless_Driving": "Reckless driving",
    "Dangerous_or_reckless_driving": "Reckless driving",
    "other": "Other",
}

# The forms are using different intervals and each original interval fits entirely
# inside its assigned period (fyi: this also includes the old interval that crosses midnight).
TIME_PERIODS = {
    "6am_-_9am": "Morning rush",
    "Morning_rush_(6am_-_9am)": "Morning rush",
    "10am_-_1pm": "Late morning or afternoon",
    "2pm_-_5pm": "Late morning or afternoon",
    "_Late_morning_(9am_-_12pm)": "Late morning or afternoon",
    "Early_afternoon_(12pm_-_3pm)": "Late morning or afternoon",
    "Late_afternoon_(3pm_-_6pm)": "Late morning or afternoon",
    "6pm_-_9pm": "Evening",
    "Evening_(6pm_-_9pm)": "Evening",
    "10pm_-_1am": "Night or early morning",
    "Night_(9pm_-_12am)": "Night or early morning",
    "Late_night_(12am_-_3am)": "Night or early morning",
    "Early_morning_(3am_-_6am)": "Night or early morning",
}


def _merge_choices(value, labels):
    """Return distinct labels for one comma-separated survey answer."""
    if pd.isna(value):
        return pd.NA
    choices = [choice.strip() for choice in value.split(",") if choice.strip()]
    return ",".join(dict.fromkeys(labels.get(choice, choice) for choice in choices)) or pd.NA


def clean_survey(raw):
    """
    Standardize traffic survey answers while keeping one row per report.

    Parameters:
        raw (pd.DataFrame): Reports from the public traffic survey snapshot.

    Returns:
        pd.DataFrame: Reports with Berkeley timestamps, comma-separated concerns
        and time periods, coordinates, and nullable response and citation fields.
    """
    survey = raw.rename(columns={
        "objectid": "report_id",
        "CreationDate": "submitted",
        "what_date_and_time_did_this_occ": "observed",
        "which_direction_did_complaint_o": "direction",
        "what_type_of_traffic_related_co": "concerns",
        "period_of_time_when_this_most_f": "time_periods",
        "field_34": "official_response",
        "field_28": "response_date",
        "field_29": "officers",
        "outcome_of_response": "outcome",
    }).copy()
    for column in ["submitted", "observed", "response_date"]:
        survey[column] = pd.to_datetime(survey[column], unit="ms", utc=True).dt.tz_convert(
            "America/Los_Angeles"
        )

    survey["concerns"] = survey["concerns"].map(lambda value: _merge_choices(value, CONCERNS))
    survey["time_periods"] = survey["time_periods"].map(lambda value: _merge_choices(value, TIME_PERIODS))
    survey["official_response"] = survey["official_response"].map(
        {"Yes": True, "Responded": True, "No": False}
    ).astype("boolean")

    # Here: "Citation(s)_issued" confirms an outcome but gives no count.
    survey["citations"] = survey["outcome"].astype("string").str.extract(
        r"(?i)\b(\d+)\s+citations?\b", expand=False
    ).astype("Int64")
    return survey


def explode_concerns(survey):
    """
    Split each report's selected concerns into separate rows.

    Parameters:
        survey (pd.DataFrame): Cleaned reports with report_id and concerns.

    Returns:
        pd.DataFrame: One report_id and concern per distinct selection.
        Reports without a selected concern have no rows in this table.
    """
    choices = survey["concerns"].astype("string").str.split(",")
    pairs = survey[["report_id"]].assign(concern=choices).explode("concern")
    pairs["concern"] = pairs["concern"].astype("string").str.strip()
    return pairs.loc[pairs["concern"].ne("")].drop_duplicates(ignore_index=True)
