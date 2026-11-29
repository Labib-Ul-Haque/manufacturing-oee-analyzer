from typing import Dict
import numpy as np
import pandas as pd


def calculate_oee_metrics(df: pd.DataFrame) -> pd.DataFrame:
    """
    Computes Availability, Performance, Quality, and OEE (%) per production record.
    Handles zero operating time and zero total units safely without division-by-zero errors.

    Standard OEE Formulas:
      - Availability = Operating Time / Planned Production Time
      - Performance  = (Ideal Cycle Time * Total Units) / Operating Time (in seconds)
      - Quality      = Good Units / Total Units
      - OEE          = Availability * Performance * Quality
    """
    result = df.copy()

    # 1. Availability
    result["availability"] = np.where(
        result["planned_production_time_min"] > 0,
        result["operating_time_min"] / result["planned_production_time_min"],
        0.0,
    )

    # 2. Performance (convert operating_time_min to seconds to match ideal_cycle_time_sec)
    operating_time_sec = result["operating_time_min"] * 60.0
    raw_performance = np.where(
        operating_time_sec > 0,
        (result["ideal_cycle_time_sec"] * result["total_units"]) / operating_time_sec,
        0.0,
    )
    # Flag records where produced units exceed physical ideal cycle capacity (>100%)
    result["performance_anomaly"] = raw_performance > 1.001
    result["performance"] = np.clip(raw_performance, 0.0, 1.0)

    # 3. Quality
    result["quality"] = np.where(
        result["total_units"] > 0,
        result["good_units"] / result["total_units"],
        0.0,
    )

    # 4. Overall Equipment Effectiveness (OEE)
    result["oee"] = result["availability"] * result["performance"] * result["quality"]

    # Percentage columns for reporting
    for col in ["availability", "performance", "quality", "oee"]:
        result[f"{col}_pct"] = (result[col] * 100.0).round(2)

    return result


def summarize_plant_oee(df_oee: pd.DataFrame) -> Dict[str, float]:
    """
    Computes time-weighted aggregate OEE across the filtered dataset.
    Uses summed times and units rather than simple averages of percentages
    to avoid Simpson's paradox across unequal shift lengths.
    """
    if df_oee.empty:
        return {"availability_pct": 0.0, "performance_pct": 0.0, "quality_pct": 0.0, "oee_pct": 0.0}

    total_planned = df_oee["planned_production_time_min"].sum()
    total_operating = df_oee["operating_time_min"].sum()
    total_ideal_run_sec = (df_oee["ideal_cycle_time_sec"] * df_oee["total_units"]).sum()
    total_units = df_oee["total_units"].sum()
    total_good = df_oee["good_units"].sum()

    availability = (total_operating / total_planned) if total_planned > 0 else 0.0
    performance = min((total_ideal_run_sec / (total_operating * 60.0)), 1.0) if total_operating > 0 else 0.0
    quality = (total_good / total_units) if total_units > 0 else 0.0
    oee = availability * performance * quality

    return {
        "availability_pct": round(availability * 100.0, 2),
        "performance_pct": round(performance * 100.0, 2),
        "quality_pct": round(quality * 100.0, 2),
        "oee_pct": round(oee * 100.0, 2),
    }