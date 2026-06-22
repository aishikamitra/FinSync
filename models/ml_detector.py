"""
Isolation Forest Anomaly Detection
Supports and refines rule-based detection with ML anomaly scores.
"""

import pandas as pd
import numpy as np
from sklearn.ensemble import IsolationForest
from sklearn.preprocessing import StandardScaler
import joblib
import os

MODEL_PATH = os.path.join(os.path.dirname(__file__), "isolation_forest.pkl")
SCALER_PATH = os.path.join(os.path.dirname(__file__), "scaler.pkl")

FEATURE_COLS = [
    "cpu_mean", "cpu_p95", "cpu_max", "cpu_std",
    "memory_mean", "network_mean",
    "idle_hour_pct", "burst_ratio", "work_off_ratio",
    "monthly_cost",
]

WASTEFUL_LABELS = ["Zombie", "Idle", "Oversized", "DevBox"]


def calculate_contamination(df: pd.DataFrame) -> float:
    """
    Calculates contamination rate from rule-based predictions.

    contamination = rule-predicted wasteful VMs / total VMs
    """

    if "predicted_label" not in df.columns:
        raise ValueError(
            "predicted_label column is required. Run rule_detector.py first."
        )

    total_vms = len(df)
    wasteful_vms = df["predicted_label"].isin(WASTEFUL_LABELS).sum()

    contamination = wasteful_vms / total_vms
    contamination = max(0.01, min(0.50, contamination))

    print("\n=== Contamination Calculation from Rule Predictions ===")
    print(f"Rule-predicted wasteful VMs: {wasteful_vms}")
    print(f"Total VMs: {total_vms}")
    print(f"Calculated contamination: {contamination:.2f}")

    return contamination


def train_isolation_forest(df: pd.DataFrame) -> tuple:
    """Train and save the Isolation Forest model."""

    X = df[FEATURE_COLS].fillna(0).values

    scaler = StandardScaler()
    X_scaled = scaler.fit_transform(X)

    contamination_rate = calculate_contamination(df)

    model = IsolationForest(
        n_estimators=200,
        contamination=contamination_rate,
        random_state=42,
        n_jobs=-1,
    )

    model.fit(X_scaled)

    joblib.dump(model, MODEL_PATH)
    joblib.dump(scaler, SCALER_PATH)

    print(f"\nModel saved → {MODEL_PATH}")
    print(f"Scaler saved → {SCALER_PATH}")

    return model, scaler


def load_models():
    model = joblib.load(MODEL_PATH)
    scaler = joblib.load(SCALER_PATH)
    return model, scaler


def get_anomaly_scores(df: pd.DataFrame, model, scaler) -> pd.DataFrame:
    """
      ml_anomaly_score : raw IsolationForest score
      ml_anomaly_flag  : 1 = anomaly, 0 = normal
      ml_score_norm    : 0-100 score, higher = more anomalous
    """

    X = df[FEATURE_COLS].fillna(0).values
    X_scaled = scaler.transform(X)

    raw_scores = model.decision_function(X_scaled)
    predictions = model.predict(X_scaled)

    min_s = raw_scores.min()
    max_s = raw_scores.max()

    norm_scores = 100 * (1 - (raw_scores - min_s) / (max_s - min_s + 1e-9))

    df = df.copy()
    df["ml_anomaly_score"] = np.round(raw_scores, 4)
    df["ml_anomaly_flag"] = (predictions == -1).astype(int)
    df["ml_score_norm"] = np.round(norm_scores, 2)

    return df


if __name__ == "__main__":
    input_path = os.path.join(
        os.path.dirname(__file__),
        "..",
        "data",
        "rule_results.csv"
    )

    if not os.path.exists(input_path):
        raise FileNotFoundError(
            "rule_results.csv not found. Run rule_detector.py first."
        )

    df = pd.read_csv(input_path)

    model, scaler = train_isolation_forest(df)
    df = get_anomaly_scores(df, model, scaler)

    output_path = os.path.join(
        os.path.dirname(__file__),
        "..",
        "data",
        "ml_results.csv"
    )

    df.to_csv(output_path, index=False)

    print(f"\nSaved ML detection results → {output_path}")

    print("\n=== Isolation Forest Results ===\n")

    print(
        df[
            [
                "instance_id",
                "predicted_label",
                "ml_anomaly_flag",
                "ml_score_norm"
            ]
        ].to_string(index=False)
    )

    print("\n=== Rule Prediction Distribution ===")
    print(df["predicted_label"].value_counts())

    print("\n=== Rule-Predicted Wasteful VM Count ===")
    rule_wasteful = df["predicted_label"].isin(WASTEFUL_LABELS).sum()
    print(f"Rule-predicted wasteful VMs: {rule_wasteful}")
    print(f"Total VMs: {len(df)}")

    print("\n=== ML Detection Summary ===")
    ml_detected = df["ml_anomaly_flag"].sum()
    print(f"ML flagged anomalies: {ml_detected}")
    print(f"ML normal VMs: {len(df) - ml_detected}")