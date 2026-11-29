# 🏭 Manufacturing Downtime & OEE Analyzer

An interactive Industry 4.0 production analytics and condition-monitoring dashboard built with **Python**, **Streamlit**, **Plotly**, **SQLite**, and **Scikit-learn**. Designed to calculate standardized Overall Equipment Effectiveness (OEE), isolate downtime bottlenecks via Pareto analysis, and flag anomalous machine telemetry shifts.

🔗 **Live Interactive App:** [Launch on Streamlit Community Cloud](https://manufacturing-oee-analyzer-by-haque-labib.streamlit.app/)

![overview_dashboard Preview](assets/overview_dashboard.png)
![overview_dashboard Preview](assets/overview_dashboard.png)
![oee_analytics Preview](assets/oee_analytics.png)
![Downtime_Analysis Preview](assets/Downtime_Analysis.png)
![Predictive_Maintenance Preview](assets/Predictive_Maintenance.png)
![Production_Reports Preview](assets/Production_Reports.png)

---

## 🎯 Business & Engineering Problem

Manufacturing floors generate continuous shift logs, downtime events, and sensor readings, yet raw spreadsheets rarely translate into clear corrective actions. This application bridges shop-floor telemetry and industrial engineering decision-making by:
1. **Standardizing OEE Tracking:** Computing Availability, Performance, Quality, and net OEE across assets, shifts, and date ranges against an 85% World-Class benchmark.
2. **Pinpointing Root-Cause Losses:** Combining an OEE Loss Waterfall with a Failure-Category Pareto Chart to prioritize high-impact maintenance and changeover reductions.
3. **Enabling Proactive Inspection:** Running an unsupervised Isolation Forest model on thermal and vibration telemetry to highlight abnormal operating shifts before catastrophic breakdown.

---

## ✨ Key Features

* **Multi-Tab Interactive Dashboard (6 Views):**
  * **Overview Dashboard:** Executive KPI ribbon, daily plant OEE trend vs. 85% target, and rule-based Engineering Action Recommendations.
  * **Machine Performance:** Asset-level OEE pillar comparisons, good vs. defective unit breakdowns, and downtime totals.
  * **OEE Analytics:** Capacity loss waterfall (Availability, Performance, Quality losses) and shift-by-shift OEE comparison.
  * **Downtime Analysis:** Pareto chart (frequency/minutes + cumulative %) by failure category, asset downtime ranking, and time-series area trends.
  * **Predictive Maintenance (Beta):** Isolation Forest anomaly detection across machine temperature (`°C`), vibration (`mm/s`), operating time, and downtime duration.
  * **Production Reports:** Filterable audit table with one-click CSV report export.
* **Data Ingestion & Validation Pipeline:** Supports both pre-loaded synthetic telemetry (5 machines, 45 days, 3 shifts) and custom user CSV uploads with strict schema, time-balance, and unit-balance validation.
* **Persistent SQLite Storage:** Stores validated production logs locally in SQLite with one-click dataset reset.

---

## 📐 OEE Methodology & Formulas

Calculations follow standard industrial engineering definitions:

$$\text{Availability} = \frac{\text{Operating Time}}{\text{Planned Production Time}}$$

$$\text{Performance} = \min\left(1.0,\; \frac{\text{Ideal Cycle Time} \times \text{Total Units}}{\text{Operating Time}}\right)$$

$$\text{Quality} = \frac{\text{Good Units}}{\text{Total Units}}$$

$$\text{OEE} = \text{Availability} \times \text{Performance} \times \text{Quality}$$

---

## 🏗️ Project Architecture

```text
manufacturing-oee-analyzer/
├── app.py                      # Streamlit multi-tab UI & interactive visualizations
├── requirements.txt            # Python dependencies
├── data/
│   ├── generate_data.py        # Synthetic manufacturing & sensor telemetry generator
│   └── sample_manufacturing_data.csv
├── src/
│   ├── __init__.py
│   ├── database.py             # SQLite persistence layer
│   ├── data_loader.py          # Schema & physical constraint validation
│   ├── oee_calculator.py       # Standardized OEE & plant summary engine
│   ├── downtime_analyzer.py    # Pareto & trend aggregation
│   ├── recommendations.py      # Automated engineering action generator
│   └── predictive_maint.py     # Isolation Forest anomaly detector
├── tests/
│   ├── test_data_validation.py # Unit tests for schema & physical integrity checks
│   └── test_oee.py             # Unit tests for OEE calculations & edge cases
└── assets/
    └── dashboard_preview.png   # Dashboard screenshot