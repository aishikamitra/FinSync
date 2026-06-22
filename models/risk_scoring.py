"""
risk_scoring.py
Risk Score Calculation and Cost Leakage Estimation
"""

import pandas as pd
import numpy as np
import os


DOWNSIZE_MAP = {
    "m5.2xlarge": ("m5.xlarge", 192.72),
    "m5.xlarge": ("m5.large", 96.36),
    "r5.large": ("t3.large", 67.74),
    "c5.xlarge": ("c5.large", 85.00),
    "m5.large": ("t3.large", 67.74),
}


TIER_THRESHOLDS = [
    (81, "Critical"),
    (61, "Optimize"),
    (31, "Monitor"),
    (0, "Healthy"),
]


def assign_risk_tier(score: float) -> str:
    for threshold, tier in TIER_THRESHOLDS:
        if score >= threshold:
            return tier
    return "Healthy"


def compute_leakage(row: pd.Series) -> dict:
    label = row.get("predicted_label", "Healthy")
    cost = float(row.get("monthly_cost", 0.0))
    cpu = float(row.get("cpu_mean", 50.0))

    if label == "Zombie":
        leakage = cost * 0.95
        action = "Terminate immediately"

    elif label == "Idle":
        waste_fraction = float(np.clip((10.0 - cpu) / 10.0, 0.50, 0.85))
        leakage = cost * waste_fraction
        action = "Terminate or hibernate"

    elif label == "Oversized":
        instance_type = row.get("instance_type", "")

        if instance_type in DOWNSIZE_MAP:
            smaller_type, smaller_cost = DOWNSIZE_MAP[instance_type]
            leakage = max(0.0, cost - smaller_cost)
            action = f"Downsize to {smaller_type}"
        else:
            leakage = cost * 0.40
            action = "Downsize instance type"

    elif label == "DevBox":
        leakage = cost * 0.65
        action = "Schedule shutdown outside office hours"

    elif label == "Bursty":
        leakage = cost * 0.0
        action = "Review scaling policy"

    else:
        leakage = 0.0
        action = "No action required"

    leakage_pct = round((leakage / cost * 100.0) if cost > 0 else 0.0, 1)

    return {
        "estimated_monthly_leakage": round(leakage, 2),
        "leakage_pct": leakage_pct,
        "recommended_action": action,
    }


def compute_risk_score(row: pd.Series) -> float:
    leakage_pct = float(row.get("leakage_pct", 0.0))
    leakage_dollars = float(row.get("estimated_monthly_leakage", 0.0))
    ml_score = float(row.get("ml_score_norm", 50.0))

    leakage_dollar_score = float(
        np.clip((leakage_dollars / 200.0) * 100.0, 0.0, 100.0)
    )

    score = (
        leakage_pct * 0.50
        + leakage_dollar_score * 0.35
        + ml_score * 0.15
    )

    return round(float(np.clip(score, 0.0, 100.0)), 1)


def add_risk_and_leakage(df: pd.DataFrame) -> pd.DataFrame:
    df = df.copy()

    leakage_cols = df.apply(
        compute_leakage,
        axis=1,
        result_type="expand"
    )

    df = pd.concat([df, leakage_cols], axis=1)

    df["risk_score"] = df.apply(compute_risk_score, axis=1)
    df["risk_tier"] = df["risk_score"].apply(assign_risk_tier)

    return df


if __name__ == "__main__":
    input_path = os.path.join(
        os.path.dirname(__file__),
        "..",
        "data",
        "ml_results.csv"
    )

    if not os.path.exists(input_path):
        raise FileNotFoundError(
            "ml_results.csv not found. Run ml_detector.py first."
        )

    df = pd.read_csv(input_path)
    df = add_risk_and_leakage(df)

    output_path = os.path.join(
        os.path.dirname(__file__),
        "..",
        "data",
        "final_results.csv"
    )

    df.to_csv(output_path, index=False)

    print(f"\nSaved final risk results → {output_path}")

    print(
        df[
            [
                "instance_id",
                "predicted_label",
                "ml_score_norm",
                "leakage_pct",
                "estimated_monthly_leakage",
                "risk_score",
                "risk_tier",
                "recommended_action",
            ]
        ].to_string(index=False)
    )

    total_leakage = df["estimated_monthly_leakage"].sum()
    total_cost = df["monthly_cost"].sum()

    print(f"\nTotal monthly cost : ${total_cost:,.2f}")
    print(f"Total est. leakage : ${total_leakage:,.2f}")

    if total_cost > 0:
        print(f"Overall waste rate : {total_leakage / total_cost * 100:.1f}%")
    else:
        print("Overall waste rate : 0.0%")