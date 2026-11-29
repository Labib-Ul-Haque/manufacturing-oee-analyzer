import pandas as pd
from sklearn.ensemble import IsolationForest
from sklearn.preprocessing import StandardScaler


def detect_maintenance_anomalies(df: pd.DataFrame, contamination: float = 0.08) -> pd.DataFrame:
    """
    Uses Scikit-learn Isolation Forest to flag anomalous operating patterns
    based on downtime duration, operating hours, machine temperature, and vibration.

    Note: Identifies statistical operating anomalies for early maintenance inspection;
    does not claim deterministic failure prediction without labeled run-to-failure history.
    """
    required_features = ["downtime_min", "operating_time_min", "machine_temp_c", "vibration_mms"]
    if df.empty or not all(col in df.columns for col in required_features):
        return pd.DataFrame()

    work_df = df.dropna(subset=required_features).copy()
    if len(work_df) < 15:
        return pd.DataFrame()

    # Scale features per machine since nominal temp/vibration varies by machine type
    results = []
    for machine_id, group in work_df.groupby("machine_id"):
        if len(group) < 10:
            continue
        grp = group.copy()
        scaler = StandardScaler()
        x_scaled = scaler.fit_transform(grp[required_features])

        model = IsolationForest(
            n_estimators=100,
            contamination=contamination,
            random_state=42,
        )
        preds = model.fit_predict(x_scaled)
        scores = model.decision_function(x_scaled)

        grp["anomaly_flag"] = preds == -1
        grp["risk_status"] = grp["anomaly_flag"].map(
            {True: "Elevated Risk (Anomaly)", False: "Normal Operating Pattern"}
        )
        # Convert decision score into an intuitive 0-100 risk index
        min_s, max_s = scores.min(), scores.max()
        if max_s > min_s:
            grp["anomaly_risk_score"] = (((max_s - scores) / (max_s - min_s)) * 100.0).round(1)
        else:
            grp["anomaly_risk_score"] = 0.0

        results.append(grp)

    if not results:
        return pd.DataFrame()

    return pd.concat(results, ignore_index=True)