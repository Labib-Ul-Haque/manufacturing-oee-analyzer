import pandas as pd
import pytest
from src.oee_calculator import calculate_oee_metrics, summarize_plant_oee


def test_standard_oee_calculation():
    """Verify exact OEE formula: Availability * Performance * Quality."""
    # Planned = 480m, Downtime = 48m -> Operating = 432m -> Availability = 0.90 (90%)
    # Ideal Cycle = 10s, Total Units = 2160 -> Ideal Time = 21600s = 360m -> Perf = 360/432 = 0.833333
    # Good Units = 1944 / 2160 -> Quality = 0.90 (90%)
    # Expected OEE = 0.90 * (360/432) * 0.90 = 0.675 -> 67.5%
    df = pd.DataFrame(
        [
            {
                "planned_production_time_min": 480.0,
                "downtime_min": 48.0,
                "operating_time_min": 432.0,
                "ideal_cycle_time_sec": 10.0,
                "total_units": 2160,
                "good_units": 1944,
                "defective_units": 216,
            }
        ]
    )
    res = calculate_oee_metrics(df)
    assert res["availability_pct"].iloc[0] == 90.0
    assert res["performance_pct"].iloc[0] == 83.33
    assert res["quality_pct"].iloc[0] == 90.0
    assert res["oee_pct"].iloc[0] == 67.5


def test_zero_operating_time_and_zero_units_safety():
    """Ensure full-shift breakdown (0 operating time, 0 units) yields 0% OEE without ZeroDivisionError."""
    df = pd.DataFrame(
        [
            {
                "planned_production_time_min": 480.0,
                "downtime_min": 480.0,
                "operating_time_min": 0.0,
                "ideal_cycle_time_sec": 15.0,
                "total_units": 0,
                "good_units": 0,
                "defective_units": 0,
            }
        ]
    )
    res = calculate_oee_metrics(df)
    assert res["availability_pct"].iloc[0] == 0.0
    assert res["performance_pct"].iloc[0] == 0.0
    assert res["quality_pct"].iloc[0] == 0.0
    assert res["oee_pct"].iloc[0] == 0.0

    summary = summarize_plant_oee(res)
    assert summary["oee_pct"] == 0.0


def test_unrealistic_performance_capped():
    """Output exceeding theoretical ideal cycle speed should be flagged and capped at 100%."""
    df = pd.DataFrame(
        [
            {
                "planned_production_time_min": 100.0,
                "downtime_min": 0.0,
                "operating_time_min": 100.0,
                "ideal_cycle_time_sec": 60.0,  # Max possible = 100 units
                "total_units": 120,  # Impossible 120 units
                "good_units": 120,
                "defective_units": 0,
            }
        ]
    )
    res = calculate_oee_metrics(df)
    assert bool(res["performance_anomaly"].iloc[0]) is True
    assert res["performance_pct"].iloc[0] == 100.0