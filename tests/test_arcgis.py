"""Tests for bpd.arcgis against an in-memory stand-in for an ArcGIS layer."""

from types import SimpleNamespace

import pytest

from bpd import arcgis
from bpd.arcgis import fetch_layer

URL = "https://example.com/FeatureServer/0"


def respond(payload):
    """Build the parts of a requests.Response that fetch_layer touches."""
    return SimpleNamespace(raise_for_status=lambda: None, json=lambda: payload)


def numbered(count):
    """Return features whose OBJECTIDs run from 1 to count."""
    return [{"attributes": {"OBJECTID": i}} for i in range(1, count + 1)]


class FakeLayer:
    """Answer fetch_layer's requests from a feature list and log every query."""

    def __init__(self, features):
        self.features = features
        self.queries = []

    def __call__(self, url, params, timeout):
        if not url.endswith("/query"):
            return respond({"objectIdField": "OBJECTID"})
        self.queries.append(params)
        start = params["resultOffset"]
        return respond({"features": self.features[start:start + params["resultRecordCount"]]})


@pytest.fixture
def serve(monkeypatch):
    """Route requests.get to a FakeLayer holding the given features."""
    def install(features):
        layer = FakeLayer(features)
        monkeypatch.setattr(arcgis.requests, "get", layer)
        return layer
    return install


@pytest.mark.parametrize(
    "count, page_size, offsets",
    [(5, 2, [0, 2, 4]), (4, 2, [0, 2, 4]), (0, 1000, [0])],
    ids=["partial last page", "full last page", "empty layer"],
)
def test_fetch_layer_returns_each_record_once(serve, count, page_size, offsets):
    """Check that paging neither drops nor repeats records."""
    layer = serve(numbered(count))

    result = fetch_layer(URL, page_size=page_size)

    assert list(result.get("OBJECTID", [])) == list(range(1, count + 1))
    assert [query["resultOffset"] for query in layer.queries] == offsets
    assert {query["orderByFields"] for query in layer.queries} == {"OBJECTID"}


def test_fetch_layer_unpacks_point_geometry(serve):
    """Check that points gain coordinates and records without one get blanks."""
    serve([
        {"attributes": {"OBJECTID": 1}, "geometry": {"x": -122.27, "y": 37.87}},
        {"attributes": {"OBJECTID": 2}, "geometry": None},
    ])

    coords = fetch_layer(URL)[["longitude", "latitude"]]

    assert coords.iloc[0].tolist() == [-122.27, 37.87]
    assert coords.iloc[1].isna().all()


def test_fetch_layer_surfaces_errors_hidden_in_ok_responses(monkeypatch):
    """Check that an error payload inside an HTTP 200 raises RuntimeError."""
    failure = respond({"error": {"message": "Invalid query parameters."}})
    monkeypatch.setattr(arcgis.requests, "get", lambda url, params, timeout: failure)

    with pytest.raises(RuntimeError, match="Invalid query parameters"):
        fetch_layer(URL)
