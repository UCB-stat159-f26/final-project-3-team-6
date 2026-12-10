"""Download records from ArcGIS Feature Service layers on the BPD Transparency Hub."""

import pandas as pd
import requests


def fetch_layer(url, where="1=1", page_size=1000, timeout=60):
    """
    Download every record from an ArcGIS Feature Service layer.

    Parameters:
        url (str): Layer URL ending in the layer index.
        where (str): SQL filter applied by the service.
        page_size (int): Number of records requested per page.
        timeout (float): Seconds to wait for each response.

    Returns:
        pd.DataFrame: One row per record. Dates are in epoch milliseconds,
        and point layers get longitude and latitude columns.
    """
    id_field = _get_json(url, {}, timeout)["objectIdField"]

    rows = []
    offset = 0
    while True:
        page = _get_json(f"{url}/query", {
            "where": where,
            "outFields": "*",
            "orderByFields": id_field,
            "resultOffset": offset,
            "resultRecordCount": page_size,
            "outSR": 4326,
        }, timeout)

        features = page.get("features", [])
        for feature in features:
            row = dict(feature["attributes"])
            geometry = feature.get("geometry")
            if geometry:
                row["longitude"] = geometry["x"]
                row["latitude"] = geometry["y"]
            rows.append(row)

        if len(features) < page_size:
            break
        offset += page_size

    return pd.DataFrame(rows)


def _get_json(url, params, timeout):
    """Send a GET request for JSON and return the parsed response."""
    response = requests.get(url, params={**params, "f": "json"}, timeout=timeout)
    response.raise_for_status()
    payload = response.json()
    if "error" in payload:
        raise RuntimeError(f"ArcGIS request failed: {payload['error'].get('message')}")
    return payload
