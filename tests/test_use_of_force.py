import pandas as pd
import pytest

from bpd.use_of_force import (
    clean_force_data,
    aggregate_subjects,
    arrest_rates,
    yearly_arrest_rates
)


def test_clean_force_data():
    df = pd.DataFrame({
        "Incident Number": [1, 1, 2, 3, 4],
        "Subject_Incident Number": [1, 1, 2, None, 4],
        "Use of Force Level": [
            "Level 1", "Level 1", "Level 3", "Level 2", "Not Appl"
        ],
        "Subject Arrested": ["Yes", "Yes", "No", "Yes", "No"],
        "OccurredDate": ["2024-01-01"] * 5
    })

    result = clean_force_data(df)

    assert len(result) == 2
    assert result["force_level"].tolist() == [1, 3]
    assert result["arrested"].tolist() == [1, 0]
    assert result["year"].tolist() == [2024, 2024]


def test_aggregate_subjects():
    df = pd.DataFrame({
        "Incident Number": [1, 1, 2],
        "Subject_Incident Number": [1, 1, 1],
        "force_level": [1, 3, 2],
        "arrested": [1, 1, 0],
        "year": [2024, 2024, 2024]
    })

    result = aggregate_subjects(df)

    assert len(result) == 2
    assert result["force_level"].tolist() == [3, 2]
    assert result["arrested"].tolist() == [1, 0]


def test_arrest_rates():
    df = pd.DataFrame({
        "force_level": [1, 1, 2, 2],
        "arrested": [1, 0, 1, 1]
    })

    result = arrest_rates(df)

    assert result["total"].tolist() == [2, 2]
    assert result["arrests"].tolist() == [1, 2]
    assert result["arrest_rate"].tolist() == [50, 100]


def test_yearly_arrest_rates():
    df = pd.DataFrame({
        "year": [2023, 2023, 2024, 2024],
        "force_level": [1, 1, 1, 1],
        "arrested": [1, 0, 1, 1]
    })

    result = yearly_arrest_rates(df)

    assert result["year"].tolist() == [2023, 2024]
    assert result["arrest_rate"].tolist() == [50, 100]


def test_conflicting_arrest_outcomes():
    df = pd.DataFrame({
        "Incident Number": [1, 1],
        "Subject_Incident Number": [1, 1],
        "force_level": [1, 2],
        "arrested": [1, 0],
        "year": [2024, 2024]
    })

    with pytest.raises(ValueError):
        aggregate_subjects(df)

def test_force_level_whitespace():
    df = pd.DataFrame({
        "Incident Number": [1, 2],
        "Subject_Incident Number": [1, 2],
        "Use of Force Level": ["Level 1 ", "Level 2 "],
        "Subject Arrested": ["Yes", "No"],
        "OccurredDate": ["2024-01-01", "2024-01-02"]
    })

    result = clean_force_data(df)

    assert len(result) == 2
    assert result["force_level"].tolist() == [1, 2]

def test_chi_square_association():
    from bpd.use_of_force import test_force_arrest_association

    df = pd.DataFrame({
        "force_level": [1, 1, 1, 1, 2, 2, 2, 2, 3, 3, 3, 3],
        "arrested": [0, 0, 0, 0, 0, 0, 1, 1, 1, 1, 1, 1]
    })

    chi2, p, dof = test_force_arrest_association(df)

    assert abs(chi2 - 8.0) < 1e-8
    assert abs(p - 0.0183156389) < 1e-8
    assert dof == 2