import os
import pandas as pd
import streamlit as st
import plotly.express as px
import plotly.graph_objects as go

from data.generate_data import generate_synthetic_manufacturing_data
from src.database import ManufacturingDatabase
from src.data_loader import validate_and_clean_dataset, DataValidationError
from src.oee_calculator import calculate_oee_metrics, summarize_plant_oee
from src.downtime_analyzer import analyze_downtime
from src.recommendations import generate_engineering_recommendations
from src.predictive_maint import detect_maintenance_anomalies

# ---------------------------------------------------------------------------
# Page Configuration & Styling
# ---------------------------------------------------------------------------
st.set_page_config(
    page_title="Manufacturing Downtime & OEE Analyzer",
    page_icon="🏭",
    layout="wide",
    initial_sidebar_state="expanded",
)

st.markdown(
    """
    <style>
    .block-container { padding-top: 1.5rem; padding-bottom: 2rem; }
    div[data-testid="metric-container"] {
        background-color: #161B22;
        border: 1px solid #30363D;
        padding: 14px 18px;
        border-radius: 8px;
    }
    </style>
    """,
    unsafe_allow_html=True,
)

SAMPLE_CSV_PATH = "data/sample_manufacturing_data.csv"
DB_PATH = "data/manufacturing.db"
db = ManufacturingDatabase(DB_PATH)


def load_initial_data() -> pd.DataFrame:
    """Loads persisted SQLite records or initializes with synthetic sample data."""
    if db.is_empty():
        if not os.path.exists(SAMPLE_CSV_PATH):
            df_sample = generate_synthetic_manufacturing_data(SAMPLE_CSV_PATH)
        else:
            df_sample = pd.read_csv(SAMPLE_CSV_PATH)
        cleaned_df, _ = validate_and_clean_dataset(df_sample)
        db.replace_production_logs(cleaned_df)
    return db.fetch_all_logs()


# ---------------------------------------------------------------------------
# Sidebar: Data Ingestion & Global Filters
# ---------------------------------------------------------------------------
st.sidebar.title("🏭 OEE Control Center")
st.sidebar.caption("Industry 4.0 Production & Downtime Analytics")

with st.sidebar.expander("📂 Data Source & CSV Upload", expanded=False):
    uploaded_file = st.file_uploader("Upload Production CSV", type=["csv"])
    if uploaded_file is not None:
        try:
            raw_upload = pd.read_csv(uploaded_file)
            clean_upload, warnings = validate_and_clean_dataset(raw_upload)
            clean_upload["data_source"] = "USER_CSV_UPLOAD"
            db.replace_production_logs(clean_upload)
            st.success(f"Loaded {len(clean_upload)} validated records into SQLite.")
            for w in warnings:
                st.warning(w)
        except DataValidationError as err:
            st.error(f"Validation Failed: {err}")
        except Exception as exc:
            st.error(f"Unexpected file error: {exc}")

    if st.button("Reset to Synthetic Demo Dataset", use_container_width=True):
        df_sample = generate_synthetic_manufacturing_data(SAMPLE_CSV_PATH)
        clean_sample, _ = validate_and_clean_dataset(df_sample)
        db.replace_production_logs(clean_sample)
        st.rerun()

df_raw = load_initial_data()

# Data provenance banner
is_synthetic = (
    df_raw.get("data_source", pd.Series(["SYNTHETIC_SIMULATION"])) == "SYNTHETIC_SIMULATION"
).all()
if is_synthetic:
    st.info(
        "**Simulation Mode:** Displaying internally consistent **synthetic manufacturing telemetry** "
        "(5 assets, 45 days, 3 shifts) stored in SQLite. Upload your own CSV in the sidebar to analyze real floor logs."
    )

# Sidebar Filters
st.sidebar.subheader("🔍 Production Filters")
min_date = pd.to_datetime(df_raw["production_date"]).min().date()
max_date = pd.to_datetime(df_raw["production_date"]).max().date()

date_range = st.sidebar.date_input(
    "Production Date Range",
    value=(min_date, max_date),
    min_value=min_date,
    max_value=max_date,
)

all_machines = sorted(df_raw["machine_name"].unique().tolist())
selected_machines = st.sidebar.multiselect(
    "Machines / Assets", options=all_machines, default=all_machines
)

all_shifts = sorted(df_raw["shift"].unique().tolist())
selected_shifts = st.sidebar.multiselect(
    "Production Shifts", options=all_shifts, default=all_shifts
)

# Apply Filters
if isinstance(date_range, tuple) and len(date_range) == 2:
    start_dt, end_dt = str(date_range[0]), str(date_range[1])
else:
    start_dt, end_dt = str(min_date), str(max_date)

filtered_df = df_raw[
    (df_raw["production_date"] >= start_dt)
    & (df_raw["production_date"] <= end_dt)
    & (df_raw["machine_name"].isin(selected_machines))
    & (df_raw["shift"].isin(selected_shifts))
].copy()

if filtered_df.empty:
    st.warning("No production records match the current filter selection. Adjust sidebar filters.")
    st.stop()

# Core Analytical Computations
df_oee = calculate_oee_metrics(filtered_df)
plant_summary = summarize_plant_oee(df_oee)
dt_results = analyze_downtime(df_oee)
recommendations = generate_engineering_recommendations(plant_summary, df_oee, dt_results)

# ---------------------------------------------------------------------------
# Header & Top KPI Ribbon
# ---------------------------------------------------------------------------
st.title("Manufacturing Downtime & OEE Analyzer")

k1, k2, k3, k4, k5 = st.columns(5)
k1.metric(
    "Overall OEE",
    f"{plant_summary['oee_pct']:.1f}%",
    delta=f"{plant_summary['oee_pct'] - 85.0:+.1f}% vs 85% Goal",
)
k2.metric("Availability", f"{plant_summary['availability_pct']:.1f}%")
k3.metric("Performance", f"{plant_summary['performance_pct']:.1f}%")
k4.metric("Quality Yield", f"{plant_summary['quality_pct']:.1f}%")
total_dt_hours = df_oee["downtime_min"].sum() / 60.0
k5.metric(
    "Total Downtime",
    f"{total_dt_hours:,.1f} hrs",
    delta=f"{int(df_oee['good_units'].sum()):,} Good Units",
    delta_color="off",
)

st.divider()

# ---------------------------------------------------------------------------
# Navigation Tabs
# ---------------------------------------------------------------------------
tab_overview, tab_machine, tab_oee, tab_downtime, tab_pred, tab_reports = st.tabs(
    [
        "📊 Overview Dashboard",
        "⚙️ Machine Performance",
        "📈 OEE Analytics",
        "⏱️ Downtime Analysis",
        "🧠 Predictive Maintenance (Beta)",
        "📑 Production Reports",
    ]
)

# === TAB 1: OVERVIEW DASHBOARD ===
with tab_overview:
    col_left, col_right = st.columns([1.3, 1])

    with col_left:
        st.subheader("Daily Plant OEE Trend")
        daily_oee = (
            df_oee.groupby("production_date", as_index=False)
            .agg(
                OEE=("oee_pct", "mean"),
                Availability=("availability_pct", "mean"),
                Performance=("performance_pct", "mean"),
                Quality=("quality_pct", "mean"),
            )
            .sort_values("production_date")
        )
        fig_trend = px.line(
            daily_oee,
            x="production_date",
            y=["OEE", "Availability", "Performance", "Quality"],
            labels={"value": "Percentage (%)", "production_date": "Date", "variable": "Metric"},
            color_discrete_sequence=["#00CC96", "#636EFA", "#FFA15A", "#AB63FA"],
        )
        fig_trend.add_hline(
            y=85.0, line_dash="dash", line_color="#EF553B", annotation_text="World-Class OEE (85%)"
        )
        fig_trend.update_layout(height=380, margin=dict(l=20, r=20, t=30, b=20))
        st.plotly_chart(fig_trend, use_container_width=True)

    with col_right:
        st.subheader("Engineering Action Recommendations")
        for rec in recommendations:
            badge = {"High": "🔴", "Medium": "🟠", "Optimal": "🟢", "Info": "🔵"}.get(
                rec["severity"], "⚪"
            )
            with st.container(border=True):
                st.markdown(f"**{badge} {rec['area']}**")
                st.caption(rec["finding"])
                st.markdown(f"**Recommended Action:** {rec['action']}")

# === TAB 2: MACHINE PERFORMANCE ===
with tab_machine:
    st.subheader("Asset-Level OEE & Production Output Comparison")
    machine_summary = (
        df_oee.groupby(["machine_id", "machine_name"], as_index=False)
        .agg(
            Availability_Pct=("availability_pct", "mean"),
            Performance_Pct=("performance_pct", "mean"),
            Quality_Pct=("quality_pct", "mean"),
            OEE_Pct=("oee_pct", "mean"),
            Total_Units=("total_units", "sum"),
            Good_Units=("good_units", "sum"),
            Defective_Units=("defective_units", "sum"),
            Downtime_Min=("downtime_min", "sum"),
        )
        .round(2)
        .sort_values("OEE_Pct", ascending=False)
    )

    fig_m_bar = px.bar(
        machine_summary,
        x="machine_name",
        y=["Availability_Pct", "Performance_Pct", "Quality_Pct", "OEE_Pct"],
        barmode="group",
        labels={"value": "Percentage (%)", "machine_name": "Machine", "variable": "KPI"},
        title="OEE Pillars by Machine",
    )
    fig_m_bar.update_layout(height=400)
    st.plotly_chart(fig_m_bar, use_container_width=True)

    st.dataframe(machine_summary, use_container_width=True, hide_index=True)

# === TAB 3: OEE ANALYTICS ===
with tab_oee:
    st.subheader("OEE Loss Waterfall & Shift Breakdown")
    c1, c2 = st.columns(2)

    with c1:
        avail_loss = 100.0 - plant_summary["availability_pct"]
        perf_loss = (plant_summary["availability_pct"] / 100.0) * (
            100.0 - plant_summary["performance_pct"]
        )
        qual_loss = (
            (plant_summary["availability_pct"] / 100.0)
            * (plant_summary["performance_pct"] / 100.0)
            * (100.0 - plant_summary["quality_pct"])
        )

        fig_waterfall = go.Figure(
            go.Waterfall(
                orientation="v",
                measure=["absolute", "relative", "relative", "relative", "total"],
                x=[
                    "Planned Capacity",
                    "Availability Loss",
                    "Performance Loss",
                    "Quality Loss",
                    "Net OEE",
                ],
                text=[
                    "100.0%",
                    f"-{avail_loss:.1f}%",
                    f"-{perf_loss:.1f}%",
                    f"-{qual_loss:.1f}%",
                    f"{plant_summary['oee_pct']:.1f}%",
                ],
                y=[100.0, -avail_loss, -perf_loss, -qual_loss, plant_summary["oee_pct"]],
                connector={"line": {"color": "rgb(120, 120, 120)"}},
            )
        )
        fig_waterfall.update_layout(title="OEE Capacity Loss Waterfall (%)", height=390)
        st.plotly_chart(fig_waterfall, use_container_width=True)

    with c2:
        shift_df = (
            df_oee.groupby("shift", as_index=False)
            .agg(
                OEE_Pct=("oee_pct", "mean"),
                Availability_Pct=("availability_pct", "mean"),
                Performance_Pct=("performance_pct", "mean"),
                Quality_Pct=("quality_pct", "mean"),
            )
            .round(2)
        )
        fig_shift = px.bar(
            shift_df,
            x="shift",
            y="OEE_Pct",
            color="shift",
            text="OEE_Pct",
            title="Average OEE by Production Shift",
            labels={"OEE_Pct": "OEE (%)", "shift": "Shift"},
        )
        fig_shift.update_layout(height=390, showlegend=False)
        st.plotly_chart(fig_shift, use_container_width=True)

    if df_oee["performance_anomaly"].any():
        flagged_count = int(df_oee["performance_anomaly"].sum())
        st.warning(
            f"Note: {flagged_count} record(s) reported output exceeding theoretical ideal cycle capacity (>100% performance) and were capped at 100% per standard OEE guidelines."
        )

# === TAB 4: DOWNTIME ANALYSIS ===
with tab_downtime:
    st.subheader("Downtime Root-Cause & Pareto Analysis")
    by_cat = dt_results["by_category"]
    by_mach = dt_results["by_machine"]
    daily_dt = dt_results["daily_trend"]

    if by_cat.empty:
        st.success("Zero downtime recorded for the selected filters.")
    else:
        col_p1, col_p2 = st.columns(2)
        with col_p1:
            fig_pareto = go.Figure()
            fig_pareto.add_trace(
                go.Bar(
                    x=by_cat["downtime_category"],
                    y=by_cat["total_downtime_min"],
                    name="Downtime (min)",
                    marker_color="#EF553B",
                )
            )
            fig_pareto.add_trace(
                go.Scatter(
                    x=by_cat["downtime_category"],
                    y=by_cat["cumulative_pct"],
                    name="Cumulative %",
                    yaxis="y2",
                    mode="lines+markers",
                    marker_color="#00CC96",
                )
            )
            fig_pareto.update_layout(
                title="Downtime Pareto Chart by Failure Category",
                yaxis=dict(title="Downtime Minutes"),
                yaxis2=dict(
                    title="Cumulative %", overlaying="y", side="right", range=[0, 105]
                ),
                height=400,
                legend=dict(orientation="h", y=1.12),
            )
            st.plotly_chart(fig_pareto, use_container_width=True)

        with col_p2:
            fig_dt_mach = px.bar(
                by_mach,
                x="total_downtime_min",
                y="machine_name",
                orientation="h",
                text="total_downtime_min",
                title="Total Downtime by Machine (Minutes)",
                labels={"total_downtime_min": "Minutes", "machine_name": "Machine"},
                color="total_downtime_min",
                color_continuous_scale="Reds",
            )
            fig_dt_mach.update_layout(height=400, yaxis=dict(autorange="reversed"))
            st.plotly_chart(fig_dt_mach, use_container_width=True)

        st.subheader("Downtime Trend Over Time")
        fig_dt_time = px.area(
            daily_dt,
            x="production_date",
            y="total_downtime_min",
            color="downtime_category",
            labels={"total_downtime_min": "Downtime (min)", "production_date": "Date"},
        )
        fig_dt_time.update_layout(height=340)
        st.plotly_chart(fig_dt_time, use_container_width=True)

# === TAB 5: PREDICTIVE MAINTENANCE ===
with tab_pred:
    st.subheader("Condition Monitoring & Anomaly Detection (Isolation Forest)")
    st.caption(
        "**Model Scope & Disclaimer:** Uses an unsupervised Scikit-learn Isolation Forest across machine temperature, "
        "vibration, operating time, and downtime duration to flag unusual telemetry patterns for proactive inspection. "
        "Anomaly flags indicate statistical deviation from baseline machine behavior rather than deterministic failure predictions."
    )

    df_anom = detect_maintenance_anomalies(df_oee)
    if df_anom.empty:
        st.info(
            "Insufficient sensor telemetry columns (`machine_temp_c`, `vibration_mms`) or sample size to run anomaly detection."
        )
    else:
        anom_only = df_anom[df_anom["anomaly_flag"]].sort_values(
            "anomaly_risk_score", ascending=False
        )
        m1, m2 = st.columns(2)
        m1.metric("Records Evaluated", f"{len(df_anom):,}")
        m2.metric("Anomalous Telemetry Shifts Flagged", f"{len(anom_only):,}")

        fig_scatter = px.scatter(
            df_anom,
            x="machine_temp_c",
            y="vibration_mms",
            color="risk_status",
            facet_col="machine_id",
            hover_data=["production_date", "shift", "downtime_category", "anomaly_risk_score"],
            color_discrete_map={
                "Normal Operating Pattern": "#00CC96",
                "Elevated Risk (Anomaly)": "#EF553B",
            },
            title="Thermal vs. Vibration Operating Envelope by Machine",
            labels={"machine_temp_c": "Temp (°C)", "vibration_mms": "Vibration (mm/s)"},
        )
        fig_scatter.update_layout(height=380)
        st.plotly_chart(fig_scatter, use_container_width=True)

        if not anom_only.empty:
            st.markdown("**Flagged High-Risk Shift Logs for Maintenance Inspection:**")
            display_cols = [
                "production_date",
                "shift",
                "machine_id",
                "machine_name",
                "machine_temp_c",
                "vibration_mms",
                "downtime_min",
                "downtime_category",
                "anomaly_risk_score",
            ]
            st.dataframe(anom_only[display_cols], use_container_width=True, hide_index=True)

# === TAB 6: PRODUCTION REPORTS ===
with tab_reports:
    st.subheader("Detailed Production & OEE Audit Log")
    report_cols = [
        "production_date",
        "shift",
        "machine_id",
        "machine_name",
        "planned_production_time_min",
        "operating_time_min",
        "downtime_min",
        "downtime_category",
        "total_units",
        "good_units",
        "defective_units",
        "availability_pct",
        "performance_pct",
        "quality_pct",
        "oee_pct",
    ]
    st.dataframe(df_oee[report_cols], use_container_width=True, hide_index=True)

    csv_export = df_oee[report_cols].to_csv(index=False).encode("utf-8")
    st.download_button(
        label="⬇️ Download Filtered OEE & Production Report (CSV)",
        data=csv_export,
        file_name="manufacturing_oee_report.csv",
        mime="text/csv",
    )