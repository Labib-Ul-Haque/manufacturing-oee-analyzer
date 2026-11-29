from typing import List, Dict
import pandas as pd


def generate_engineering_recommendations(
    summary_oee: Dict[str, float],
    df_oee: pd.DataFrame,
    downtime_analysis: Dict[str, pd.DataFrame],
) -> List[Dict[str, str]]:
    """
    Rule-based Industrial Engineering recommendation engine.
    Evaluates calculated OEE pillars, Pareto downtime drivers, and machine bottlenecks.
    """
    recommendations: List[Dict[str, str]] = []

    if df_oee.empty:
        return recommendations

    avail = summary_oee["availability_pct"]
    perf = summary_oee["performance_pct"]
    qual = summary_oee["quality_pct"]
    oee = summary_oee["oee_pct"]

    # 1. World-Class OEE Benchmark Check (85% standard)
    if oee >= 85.0:
        recommendations.append(
            {
                "severity": "Optimal",
                "area": "Plant OEE Benchmark",
                "finding": f"Overall OEE is {oee:.1f}%, meeting World-Class Manufacturing standards (>=85%).",
                "action": "Maintain current Preventive Maintenance (PM) schedules and standardize best-performing shift procedures.",
            }
        )
    else:
        gap = round(85.0 - oee, 1)
        recommendations.append(
            {
                "severity": "Info",
                "area": "Plant OEE Benchmark",
                "finding": f"Overall OEE is {oee:.1f}%, trailing the 85.0% World-Class target by {gap} percentage points.",
                "action": "Prioritize the lowest-scoring OEE component below to capture the fastest efficiency gains.",
            }
        )

    # 2. Availability Pillar Analysis
    if avail < 85.0:
        recommendations.append(
            {
                "severity": "High",
                "area": "Availability Loss",
                "finding": f"Plant Availability is {avail:.1f}% (below 85.0% threshold), indicating significant unplanned stops or long changeovers.",
                "action": "Audit unplanned stop logs and implement Quick Changeover (SMED) practices on high-downtime lines.",
            }
        )

    # 3. Performance Pillar Analysis
    if perf < 90.0:
        recommendations.append(
            {
                "severity": "Medium",
                "area": "Performance / Speed Loss",
                "finding": f"Performance efficiency is {perf:.1f}% (below 90.0% target), reflecting minor idling, micro-stops, or reduced cycle speed.",
                "action": "Verify PLC feed-rate overrides, sensor blocking delays, and ideal cycle time standards across shifts.",
            }
        )

    # 4. Quality Pillar Analysis
    if qual < 98.0:
        total_defects = int(df_oee["defective_units"].sum())
        recommendations.append(
            {
                "severity": "High",
                "area": "Quality & Scrap Loss",
                "finding": f"First-pass Quality yield is {qual:.1f}% ({total_defects:,} defective units recorded).",
                "action": "Perform root-cause defect correlation against post-maintenance startups and tool wear intervals.",
            }
        )

    # 5. Dominant Downtime Category (Pareto Driver)
    by_cat = downtime_analysis.get("by_category", pd.DataFrame())
    if not by_cat.empty:
        top_cat = by_cat.iloc[0]
        cat_name = top_cat["downtime_category"]
        cat_share = top_cat["share_pct"]
        cat_mins = top_cat["total_downtime_min"]

        action_map = {
            "Mechanical failure": "Transition critical bearings/actuators from reactive repair to condition-based predictive maintenance.",
            "Electrical failure": "Inspect control cabinet thermal loads, servo drives, and sensor wiring harnesses.",
            "Setup and changeover": "Apply SMED (Single-Minute Exchange of Die) to separate internal vs. external setup tasks.",
            "Material shortage": "Review line-side Kanban buffer levels and upstream raw material replenishment triggers.",
            "Operator-related downtime": "Standardize HMI standard operating procedures (SOPs) and cross-train shift operators.",
            "Maintenance": "Optimize scheduled PM checklists to reduce planned maintenance duration.",
        }
        specific_action = action_map.get(
            cat_name, "Conduct a 5-Whys root-cause analysis on top recurring stop events."
        )

        recommendations.append(
            {
                "severity": "High",
                "area": f"Primary Downtime Driver: {cat_name}",
                "finding": f"'{cat_name}' accounts for {cat_share:.1f}% ({cat_mins:,.0f} mins) of all recorded downtime.",
                "action": specific_action,
            }
        )

    # 6. Bottleneck Machine Identification
    machine_oee = (
        df_oee.groupby(["machine_id", "machine_name"], as_index=False)["oee_pct"]
        .mean()
        .sort_values("oee_pct", ascending=True)
    )
    if not machine_oee.empty:
        worst_m = machine_oee.iloc[0]
        recommendations.append(
            {
                "severity": "Medium",
                "area": f"Bottleneck Asset: {worst_m['machine_name']}",
                "finding": f"{worst_m['machine_id']} ({worst_m['machine_name']}) has the lowest mean OEE at {worst_m['oee_pct']:.1f}%.",
                "action": f"Focus Kaizen improvement sprint and telemetry monitoring on {worst_m['machine_id']}.",
            }
        )

    return recommendations