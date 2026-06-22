"""
Rule-Based Detection Engine
Transparent, explainable rules to classify each VM.
"""

import os
import pandas as pd
import numpy as np

LARGE_INSTANCES = {"m5.xlarge", "m5.2xlarge", "r5.large", "c5.xlarge", "m5.large"}


def apply_rules(row: pd.Series) -> dict:
    cpu_mean = row["cpu_mean"]
    cpu_max = row["cpu_max"]
    memory_mean = row["memory_mean"]
    network_mean = row["network_mean"]
    idle_pct = row["idle_hour_pct"]

    work_cpu_mean = row["work_cpu_mean"]
    off_cpu_mean = row["off_cpu_mean"]
    work_off_ratio = row["work_off_ratio"]
    burst_ratio = row["burst_ratio"]
    instance_type = row["instance_type"]

    if cpu_mean < 5 and memory_mean < 25 and idle_pct > 80 and network_mean < 300:
        return {
            "predicted_label": "Zombie",
            "rule_fired": "Very low CPU, low memory, high idle hours, and low network usage",
            "confidence": 0.95,
        }

    if cpu_mean < 12 and memory_mean < 45 and idle_pct > 55:
        return {
            "predicted_label": "Idle",
            "rule_fired": "Low average CPU, low memory, and many idle hours",
            "confidence": 0.90,
        }

    if work_cpu_mean > 15 and off_cpu_mean < 10 and work_off_ratio > 2.0:
        return {
            "predicted_label": "DevBox",
            "rule_fired": "VM is active during work hours and mostly idle outside work hours",
            "confidence": 0.88,
        }

    if cpu_mean < 20 and cpu_max > 60 and burst_ratio > 3.0:
        return {
            "predicted_label": "Bursty",
            "rule_fired": "Low average CPU with occasional high CPU spikes",
            "confidence": 0.86,
        }

    if cpu_mean < 35 and memory_mean < 60 and instance_type in LARGE_INSTANCES:
        return {
            "predicted_label": "Oversized",
            "rule_fired": f"Large instance with low average CPU and memory usage ({instance_type})",
            "confidence": 0.85,
        }

    return {
        "predicted_label": "Healthy",
        "rule_fired": "No waste pattern detected",
        "confidence": 0.75,
    }


def run_rule_detection(df: pd.DataFrame) -> pd.DataFrame:
    results = df.apply(apply_rules, axis=1, result_type="expand")
    df = pd.concat([df, results], axis=1)

    out_path = os.path.join(
        os.path.dirname(__file__),
        "..",
        "data",
        "rule_results.csv"
    )

    df.to_csv(out_path, index=False)
    print(f"\nSaved rule detection results → {out_path}")

    return df
    


if __name__ == "__main__":
    import os

    feat_path = os.path.join(os.path.dirname(__file__), "..", "data", "features.csv")
    df = pd.read_csv(feat_path)

    df = run_rule_detection(df)

    print(
        df[
            [
                "instance_id",
                "ground_truth_label",
                "predicted_label",
                "rule_fired",
                "confidence",
            ]
        ].to_string()
    )

    acc = (df["predicted_label"] == df["ground_truth_label"]).mean()
    print(f"\nRule-based accuracy: {acc:.2%}")

    print("\nPredicted Label Counts:")
    print(df["predicted_label"].value_counts())