from typing import Dict
import pandas as pd


def analyze_downtime(df: pd.DataFrame) -> Dict[str, pd.DataFrame]:
    """
    Performs Pareto, machine-level, and time-series downtime analysis.
    Excludes 'None' category (zero-downtime runs) from failure breakdowns.
    """
    dt_events = df[df["downtime_min"] > 0].copy()

    if dt_events.empty:
        empty_df = pd.DataFrame()
        return {
            "by_category": empty_df,
            "by_machine": empty_df,
            "daily_trend": empty_df,
        }

    # 1. Pareto Distribution by Category
    by_category = (
        dt_events.groupby("downtime_category", as_index=False)
        .agg(
            total_downtime_min=("downtime_min", "sum"),
            incident_count=("downtime_min", "count"),
            avg_duration_min=("downtime_min", "mean"),
        )
        .sort_values(by="total_downtime_min", ascending=False)
    )
    total_dt = by_category["total_downtime_min"].sum()
    by_category["share_pct"] = (by_category["total_downtime_min"] / total_dt * 100.0).round(2)
    by_category["cumulative_pct"] = by_category["share_pct"].cumsum().round(2)
    by_category["avg_duration_min"] = by_category["avg_duration_min"].round(1)

    # 2. Downtime by Machine
    by_machine = (
        dt_events.groupby(["machine_id", "machine_name"], as_index=False)
        .agg(
            total_downtime_min=("downtime_min", "sum"),
            incident_count=("downtime_min", "count"),
        )
        .sort_values(by="total_downtime_min", ascending=False)
    )

    # 3. Daily Downtime Trend
    daily_trend = (
        df.groupby(["production_date", "downtime_category"], as_index=False)
        .agg(total_downtime_min=("downtime_min", "sum"))
        .sort_values("production_date")
    )
    daily_trend = daily_trend[daily_trend["total_downtime_min"] > 0]

    return {
        "by_category": by_category,
        "by_machine": by_machine,
        "daily_trend": daily_trend,
    }