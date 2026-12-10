"""Functions for the Calls for Service dataset."""

import pandas as pd

TIMEZONE = "America/Los_Angeles"
CALL_TYPE = r"^(?:CFS )?(?P<call_code>.+?) - (?P<call_type>.+)$"
FLAGS = {"mental_health": "Mental Health", "homeless": "Homeless"}


def clean_calls(raw):
    """
    Convert raw Calls for Service records into one tidy row per dated call.

    Parameters:
        raw (pd.DataFrame): Records from the Calls for Service layer, with
            CreateDatetime in UTC epoch milliseconds.

    Returns:
        pd.DataFrame: One row per incident with a timestamp, sorted by time,
        with columns incident_number, created (Berkeley time), year, month,
        call_code, call_type, source, priority, and dispositions.
    """
    calls = raw.dropna(subset=["CreateDatetime"]).drop_duplicates("Incident_Number")
    created = pd.to_datetime(calls["CreateDatetime"], unit="ms", utc=True).dt.tz_convert(TIMEZONE)

    labels = calls["Call_Type"].str.extract(CALL_TYPE)
    labels["call_type"] = labels["call_type"].fillna(calls["Call_Type"])

    priority = calls["Priority"].str.removeprefix("Level").str.strip()

    return pd.DataFrame({
        "incident_number": calls["Incident_Number"],
        "created": created,
        "year": created.dt.year,
        "month": created.dt.strftime("%Y-%m"),
        "call_code": labels["call_code"],
        "call_type": labels["call_type"],
        "source": calls["Source"],
        "priority": priority.mask(priority == ""),
        "dispositions": calls["Dispositions"],
    }).sort_values("created", ignore_index=True)


def flag_dispositions(calls, flags=None):
    """
    Add a True/False column for each disposition label of interest.

    Parameters:
        calls (pd.DataFrame): Cleaned calls with a dispositions column of
            comma-separated labels.
        flags (dict): Maps each new column name to the exact label it
            detects. Defaults to FLAGS (mental_health and homeless).

    Returns:
        pd.DataFrame: A copy of calls with one boolean column per flag.
    """
    flags = flags or FLAGS
    indicators = (
        calls["dispositions"]
        .str.replace(r"\s*,\s*", ",", regex=True)
        .str.get_dummies(sep=",")
        .reindex(columns=list(flags.values()), fill_value=0)
        .set_axis(list(flags), axis=1)
        .astype(bool)
    )
    return calls.join(indicators)
