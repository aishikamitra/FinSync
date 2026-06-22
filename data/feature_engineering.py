import pandas as pd
import numpy as np
import os


def engineer_features(df: pd.DataFrame) -> pd.DataFrame:
    df = df.copy()

    df["timestamp"] = pd.to_datetime(df["timestamp"])
    df["hour_of_day"] = df["timestamp"].dt.hour
    df["day_of_week"] = df["timestamp"].dt.dayofweek

    df["is_work_hour"] = (
        (df["hour_of_day"] >= 9)
        & (df["hour_of_day"] <= 18)
        & (df["day_of_week"] < 5)
    ).astype(int)

    df["is_idle_hour"] = (df["cpu_utilization"] < 5).astype(int)

    features = []

    for instance_id, grp in df.groupby("instance_id"):
        cpu = grp["cpu_utilization"]
        mem = grp["memory_utilization"]
        net = grp["network_in"] + grp["network_out"]

        work = grp[grp["is_work_hour"] == 1]["cpu_utilization"]
        off = grp[grp["is_work_hour"] == 0]["cpu_utilization"]

        row = {
            "instance_id": instance_id,
            "instance_type": grp["instance_type"].iloc[0],
            "region": grp["region"].iloc[0],
            "monthly_cost": grp["monthly_cost"].iloc[0],

            "cpu_mean": round(cpu.mean(), 3),
            "cpu_median": round(cpu.median(), 3),
            "cpu_max": round(cpu.max(), 3),
            "cpu_min": round(cpu.min(), 3),
            "cpu_std": round(cpu.std(), 3),
            "cpu_p95": round(np.percentile(cpu, 95), 3),
            "cpu_p5": round(np.percentile(cpu, 5), 3),

            "memory_mean": round(mem.mean(), 3),
            "memory_max": round(mem.max(), 3),

            "network_mean": round(net.mean(), 4),
            "network_max": round(net.max(), 4),
            "network_in_mean": round(grp["network_in"].mean(), 4),
            "network_out_mean": round(grp["network_out"].mean(), 4),

            "idle_hour_pct": round(grp["is_idle_hour"].mean() * 100, 2),

            "work_cpu_mean": round(work.mean(), 3) if len(work) > 0 else 0,
            "off_cpu_mean": round(off.mean(), 3) if len(off) > 0 else 0,

            "work_off_ratio": round(
                work.mean() / (off.mean() + 0.001), 3
            ) if len(work) > 0 and len(off) > 0 else 1.0,

            "burst_ratio": round(cpu.max() / (cpu.mean() + 0.001), 3),
        }

        if "ground_truth_label" in grp.columns:
            row["ground_truth_label"] = grp["ground_truth_label"].iloc[0]

        features.append(row)

    return pd.DataFrame(features)


if __name__ == "__main__":
    raw_path = os.path.join(os.path.dirname(__file__), "raw_vm_data.csv")
    df_raw = pd.read_csv(raw_path)

    df_feat = engineer_features(df_raw)

    out_path = os.path.join(os.path.dirname(__file__), "features.csv")
    df_feat.to_csv(out_path, index=False)

    print(f"Saved {len(df_feat)} VM rows -> {out_path}")

    display_cols = [
        "instance_id",
        "instance_type",
        "cpu_mean",
        "idle_hour_pct",
    ]

    if "ground_truth_label" in df_feat.columns:
        display_cols.append("ground_truth_label")

    print(df_feat[display_cols].to_string())