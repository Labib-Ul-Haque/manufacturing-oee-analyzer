from typing import Tuple, List
import pandas as pd

REQUIRED_COLUMNS = [
    "production_date",
    "shift",
    "machine_id",
    "machine_name",
    "planned_production_time_min",
    "downtime_min",
    "operating_time_min",
    "downtime_category",
    "ideal_cycle_time_sec",
    "total_units",
    "good_units",
    "defective_units",
]

VALID_DOWNTIME_CATEGORIES = {
    "Mechanical failure",
    "Electrical failure",
    "Material shortage",
    "Setup and changeover",
    "Operator-related downtime",
    "Maintenance",
    "Other",
    "None",
}


class DataValidationError(Exception):
    """Raised when uploaded manufacturing data violates schema or physical constraints."""


def validate_and_clean_dataset(df: pd.DataFrame) -> Tuple[pd.DataFrame, List[str]]:
    """
    Validates manufacturing CSV schema, data types, and physical production rules.
    Raises DataValidationError if critical defects exist; returns cleaned DataFrame and warnings.
    """
    if df is None or df.empty:
        raise DataValidationError("The uploaded dataset is empty.")

    # Normalize column headers
    df = df.copy()
    df.columns = [c.strip().lower() for c in df.columns]

    missing_cols = [col for col in REQUIRED_COLUMNS if col not in df.columns]
    if missing_cols:
        raise DataValidationError(
            f"Missing required columns: {', '.join(missing_cols)}"
        )

    # Pandas reads the string "None" in CSVs as NaN; normalize downtime_category before null checks
    df["downtime_category"] = (
        df["downtime_category"].fillna("None").astype(str).str.strip()
    )
    df.loc[df["downtime_category"] == "", "downtime_category"] = "None"

    # Check for null values in critical columns
    null_counts = df[REQUIRED_COLUMNS].isnull().sum()
    cols_with_nulls = null_counts[null_counts > 0]
    if not cols_with_nulls.empty:
        details = ", ".join([f"{k} ({v} missing)" for k, v in cols_with_nulls.items()])
        raise DataValidationError(
            f"Dataset contains missing values in required fields: {details}"
        )

    # Validate date formatting
    try:
        df["production_date"] = pd.to_datetime(df["production_date"]).dt.strftime("%Y-%m-%d")
    except Exception as exc:
        raise DataValidationError(f"Invalid date format in 'production_date': {exc}") from exc

    # Enforce numeric types
    numeric_cols = [
        "planned_production_time_min",
        "downtime_min",
        "operating_time_min",
        "ideal_cycle_time_sec",
        "total_units",
        "good_units",
        "defective_units",
    ]
    for col in numeric_cols:
        df[col] = pd.to_numeric(df[col], errors="coerce")
        if df[col].isnull().any():
            raise DataValidationError(f"Non-numeric values found in column '{col}'.")

    # Physical & Manufacturing Integrity Checks
    if (df["planned_production_time_min"] <= 0).any():
        raise DataValidationError("Planned production time must be strictly greater than 0.")

    if (df["ideal_cycle_time_sec"] <= 0).any():
        raise DataValidationError("Ideal cycle time must be strictly greater than 0.")

    if (
        (df["downtime_min"] < 0).any()
        or (df["operating_time_min"] < 0).any()
        or (df["total_units"] < 0).any()
        or (df["good_units"] < 0).any()
        or (df["defective_units"] < 0).any()
    ):
        raise DataValidationError("Negative values are not allowed for time or unit counts.")

    # Time balance check (allow 0.5 min rounding tolerance)
    time_diff = (
        df["operating_time_min"] + df["downtime_min"] - df["planned_production_time_min"]
    ).abs()
    if (time_diff > 0.5).any():
        bad_rows = int((time_diff > 0.5).sum())
        raise DataValidationError(
            f"Time mismatch in {bad_rows} row(s): Operating Time + Downtime must equal Planned Production Time."
        )

    # Unit balance check
    if (df["good_units"] + df["defective_units"] != df["total_units"]).any():
        bad_rows = int(
            (df["good_units"] + df["defective_units"] != df["total_units"]).sum()
        )
        raise DataValidationError(
            f"Unit count mismatch in {bad_rows} row(s): Good Units + Defective Units must equal Total Units."
        )

    # Map unknown downtime categories safely to 'Other' with a warning
    warnings: List[str] = []
    unknown_cats = set(df["downtime_category"].unique()) - VALID_DOWNTIME_CATEGORIES
    if unknown_cats:
        warnings.append(
            f"Unrecognized downtime categories mapped to 'Other': {', '.join(sorted(unknown_cats))}"
        )
        df.loc[~df["downtime_category"].isin(VALID_DOWNTIME_CATEGORIES), "downtime_category"] = "Other"

    return df, warnings