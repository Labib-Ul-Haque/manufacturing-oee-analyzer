import pandas as pd
import pytest
from src.data_loader import validate_and_clean_dataset, DataValidationError


def _valid_row() -> dict:
    return {
        "production_date": "2026-10-01",
        "shift": "Shift 1 (06:00-14:00)",
        "machine_id": "MCH-101",
        "machine_name": "CNC Milling Center A1",
        "planned_production_time_min": 480.0,
        "downtime_min": 30.0,
        "operating_time_min": 450.0,
        "downtime_category": "Mechanical failure",
        "ideal_cycle_time_sec": 15.0,
        "total_units": 1600,
        "good_units": 1560,
        "defective_units": 40,
    }


def test_valid_dataset_passes():
    df = pd.DataFrame([_valid_row()])
    cleaned, warnings = validate_and_clean_dataset(df)
    assert len(cleaned) == 1
    assert warnings == []


def test_missing_column_raises_error():
    row = _valid_row()
    del row["downtime_min"]
    df = pd.DataFrame([row])
    with pytest.raises(DataValidationError, match="Missing required columns"):
        validate_and_clean_dataset(df)


def test_time_balance_violation_raises_error():
    row = _valid_row()
    row["operating_time_min"] = 470.0  # 470 + 30 != 480
    df = pd.DataFrame([row])
    with pytest.raises(DataValidationError, match="Time mismatch"):
        validate_and_clean_dataset(df)


def test_unit_balance_violation_raises_error():
    row = _valid_row()
    row["good_units"] = 1590  # 1590 + 40 != 1600
    df = pd.DataFrame([row])
    with pytest.raises(DataValidationError, match="Unit count mismatch"):
        validate_and_clean_dataset(df)