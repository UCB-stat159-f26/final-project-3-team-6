"""Load and validate Berkeley Police Beats data."""

from pathlib import Path

import numpy as np
import pandas as pd


SOURCE_COLUMNS = {
    "Sector": "sector",
    "Shape__Area": "shape_area",
    "Shape__Length": "shape_length",
    "areasqmile": "area_sq_mi",
    "lengthmile": "length_mi",
}


def load_beats(path: str | Path) -> pd.DataFrame:
    """Read a Police Beats CSV and return a DataFrame sorted by sector ID.

    Sector IDs must be unique positive integers. Shape measurements must
    be finite and positive. Missing mileage values are retained for the audit.
    """
    raw = pd.read_csv(path, encoding="utf-8-sig")
    missing = SOURCE_COLUMNS.keys() - set(raw.columns)
    if missing:
        raise ValueError(f"Missing Police Beats columns: {sorted(missing)}")

    beats = raw[list(SOURCE_COLUMNS)].rename(columns=SOURCE_COLUMNS)
    beats = beats.apply(pd.to_numeric, errors="raise")

    # Validate IDs before converting to integers so fractions are caught.
    sectors = beats["sector"]
    if (
        beats.empty
        or not np.isfinite(sectors).all()
        or (sectors <= 0).any()
        or (sectors % 1 != 0).any()
        or sectors.duplicated().any()
    ):
        raise ValueError("Expected one row per positive integer sector ID")

    shapes = beats[["shape_area", "shape_length"]].to_numpy()
    if not np.isfinite(shapes).all() or (shapes <= 0).any():
        raise ValueError("Shape measurements must be finite and positive")

    return beats.astype({"sector": int}).sort_values("sector", ignore_index=True)


def audit_measurements(beats: pd.DataFrame) -> pd.DataFrame:
    """Return missing and distinct nonmissing counts for each measurement.

    Accept the DataFrame produced by load_beats. Return one row per
    measurement field, with columns field, missing, and distinct_present.
    """
    measurements = beats[["area_sq_mi", "length_mi", "shape_area", "shape_length"]]

    return pd.DataFrame({
        "field": measurements.columns,
        "missing": measurements.isna().sum().to_numpy(),
        "distinct_present": measurements.nunique(dropna=True).to_numpy(),
    })


def area_shares(beats: pd.DataFrame) -> pd.DataFrame:
    """Return each sector's percentage of the total reported shape area.

    The input is a DataFrame with sector IDs and positive shape_area values.
    The output has columns sector and area_share_pct, ordered from largest
    share to smallest. Ties are ordered by sector ID.
    """
    total_area = beats["shape_area"].sum()
    shares = beats[["sector"]].assign(
        area_share_pct=100 * beats["shape_area"] / total_area
    )
    return shares.sort_values(
        ["area_share_pct", "sector"], ascending=[False, True], ignore_index=True
    )


def rank_shapes(beats: pd.DataFrame) -> pd.DataFrame:
    """Return area and perimeter ranks for each sector.

    The input has columns sector, shape_area, and shape_length. The
    output keeps the input row order and includes sector, area_rank,
    perimeter_rank, and rank_gap. Rank 1 means largest, and tied values
    receive their average rank.
    """
    ranks = beats[["sector"]].assign(
        area_rank=beats["shape_area"].rank(ascending=False, method="average"),
        perimeter_rank=beats["shape_length"].rank(ascending=False, method="average"),
    )

    # A positive gap means the beat ranks closer to first by perimeter.
    return ranks.assign(rank_gap=ranks["area_rank"] - ranks["perimeter_rank"])


def leave_one_out_rank_agreement(beats: pd.DataFrame) -> pd.DataFrame:
    """Recalculate the rank correlation after omitting each beat in turn.

    The input is a cleaned DataFrame with at least three sectors. The
    output contains one row per omitted sector, with columns
    omitted_sector and spearman_r. A constant rank series gives NaN.
    """
    if len(beats) < 3:
        raise ValueError("At least three sectors are required")

    results = []
    for sector in beats["sector"]:
        remaining = beats.loc[beats["sector"].ne(sector)]

        # Recompute both rankings using only the remaining beats.
        ranks = rank_shapes(remaining)
        area = ranks["area_rank"]
        perimeter = ranks["perimeter_rank"]

        correlation = np.nan
        if area.nunique() > 1 and perimeter.nunique() > 1:
            correlation = area.corr(perimeter)

        results.append({"omitted_sector": sector, "spearman_r": correlation})

    return pd.DataFrame(results)
