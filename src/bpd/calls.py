"""Functions for the Calls for Service dataset."""

import pandas as pd

TIMEZONE = "America/Los_Angeles"
CALL_TYPE = r"^(?:CFS )?(?P<call_code>.+?) - (?P<call_type>.+)$"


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
