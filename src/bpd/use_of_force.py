import pandas as pd


def clean_force_data(df):
    """
    Clean use of force records and standardize variables.

    Parameters:
        df (pd.DataFrame): Original use of force records.

    Returns:
        pd.DataFrame: Cleaned records with numeric force
        levels, binary arrest outcomes, and years.
    """
    df = df.copy().drop_duplicates()
    df = df.dropna(subset=["Incident Number", "Subject_Incident Number"])
    df["force_level"] = df["Use of Force Level"].str.strip().map({
    "Level 1": 1, "Level 2": 2, "Level 3": 3, "Level 4": 4
})
    df["arrested"] = df["Subject Arrested"].map({"Yes": 1, "No": 0})
    df["date"] = pd.to_datetime(df["OccurredDate"], errors="coerce", utc=True)
    df["year"] = df["date"].dt.year
    return df.dropna(subset=["force_level", "arrested", "year"])


def aggregate_subjects(df):
    """
    Consolidate records into unique subject-incident pairs.

    Parameters:
        df (pd.DataFrame): Cleaned use of force records.

    Returns:
        pd.DataFrame: One row per subject-incident pair,
        containing maximum force level and arrest outcome.
    """
    keys = ["Incident Number", "Subject_Incident Number"]
    groups = df.groupby(keys)
    if (groups["arrested"].nunique() > 1).any():
        raise ValueError("Conflicting arrest outcomes")
    if (groups["year"].nunique() > 1).any():
        raise ValueError("Conflicting incident years")
    return groups.agg(
        force_level=("force_level", "max"),
        arrested=("arrested", "first"),
        year=("year", "first")
    ).reset_index()


def arrest_rates(df):
    """
    Calculate arrest rates by maximum force level.

    Parameters:
        df (pd.DataFrame): Aggregated subject-incident data.

    Returns:
        pd.DataFrame: Subject counts, arrest counts,
        and arrest percentages for each force level.
    """
    summary = df.groupby("force_level")["arrested"].agg(
        total="count", arrests="sum"
    ).reset_index()
    summary["arrest_rate"] = 100 * summary["arrests"] / summary["total"]
    return summary


def yearly_arrest_rates(df):
    """
    Calculate arrest rates by year and maximum force level.

    Parameters:
        df (pd.DataFrame): Aggregated subject-incident data.

    Returns:
        pd.DataFrame: Annual subject counts, arrest counts,
        and arrest percentages for each force level.
    """
    summary = df.groupby(["year", "force_level"])["arrested"].agg(
        total="count", arrests="sum"
    ).reset_index()
    summary["arrest_rate"] = 100 * summary["arrests"] / summary["total"]
    return summary

def test_force_arrest_association(df):
    """Test independence between force level and arrest outcome.

    Excludes Level 4 due to its small sample size.
    Returns the chi-square statistic, p-value, and degrees of freedom.
    """
    from scipy.stats import chi2_contingency

    df = df[df["force_level"].isin([1, 2, 3])]
    table = pd.crosstab(df["force_level"], df["arrested"])
    chi2, p, dof, expected = chi2_contingency(table)

    return chi2, p, dof