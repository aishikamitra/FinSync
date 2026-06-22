"""
Generates realistic hourly utilization data for ~30 VMs over 30 days.
Categories: Healthy, Idle, Zombie, Oversized, DevBox, Bursty
"""

import numpy as np
import pandas as pd
from datetime import datetime, timedelta
import os

np.random.seed(42)


INSTANCE_TYPES = {
    "t3.micro":   {"vcpu": 2,  "ram_gb": 1,   "monthly_cost": 8.47},
    "t3.small":   {"vcpu": 2,  "ram_gb": 2,   "monthly_cost": 16.93},
    "t3.medium":  {"vcpu": 2,  "ram_gb": 4,   "monthly_cost": 33.87},
    "t3.large":   {"vcpu": 2,  "ram_gb": 8,   "monthly_cost": 67.74},
    "m5.large":   {"vcpu": 2,  "ram_gb": 8,   "monthly_cost": 96.36},
    "m5.xlarge":  {"vcpu": 4,  "ram_gb": 16,  "monthly_cost": 192.72},
    "m5.2xlarge": {"vcpu": 8,  "ram_gb": 32,  "monthly_cost": 385.44},
    "c5.large":   {"vcpu": 2,  "ram_gb": 4,   "monthly_cost": 85.00},
    "c5.xlarge":  {"vcpu": 4,  "ram_gb": 8,   "monthly_cost": 170.00},
    "r5.large":   {"vcpu": 2,  "ram_gb": 16,  "monthly_cost": 126.00},
}

REGIONS = ["us-east-1", "us-west-2", "eu-west-1", "ap-south-1"]


VM_PROFILES = [
    ("Healthy",   16, ["t3.medium", "m5.large", "c5.large"]),
    ("Idle",       4, ["t3.medium", "m5.large", "t3.large"]),
    ("Zombie",     2, ["t3.small",  "m5.large", "t3.medium"]),
    ("Oversized",  3, ["m5.xlarge", "m5.2xlarge", "r5.large", "c5.xlarge"]),
    ("DevBox",     2, ["t3.medium", "t3.large", "m5.large"]),
    ("Bursty",     3, ["t3.medium", "c5.large", "m5.large"]),
]


def generate_hourly_cpu(label: str, hours: int, rng: np.random.Generator) -> np.ndarray:
    if label == "Healthy":
        base = rng.uniform(30, 65, hours)
        noise = rng.normal(0, 5, hours)
        return np.clip(base + noise, 5, 95)

    elif label == "Idle":
        base = rng.uniform(1, 6, hours)
        noise = rng.normal(0, 1, hours)
        return np.clip(base + noise, 0.1, 15)

    elif label == "Zombie":
        base = rng.uniform(0.1, 1.5, hours)
        noise = rng.normal(0, 0.3, hours)
        return np.clip(base + noise, 0.01, 3)

    elif label == "Oversized":
        base = rng.uniform(5, 18, hours)
        noise = rng.normal(0, 3, hours)
        return np.clip(base + noise, 1, 30)

    elif label == "DevBox":
        cpu = np.zeros(hours)
        for i in range(hours):
            hour_of_day = i % 24
            day_of_week = (i // 24) % 7
            is_weekend = day_of_week >= 5
            is_work_hour = 9 <= hour_of_day <= 18
            if is_weekend or not is_work_hour:
                cpu[i] = rng.uniform(0.1, 1.5)
            else:
                cpu[i] = rng.uniform(25, 70) + rng.normal(0, 8)
        return np.clip(cpu, 0.01, 95)

    elif label == "Bursty":
        base = rng.uniform(2, 8, hours)
        # Inject ~15 burst windows
        burst_starts = rng.integers(0, hours - 3, size=15)
        for start in burst_starts:
            burst_len = rng.integers(1, 4)
            end = min(start + burst_len, hours)
            base[start:end] = rng.uniform(70, 95, end - start)
        noise = rng.normal(0, 1, hours)
        return np.clip(base + noise, 0.01, 100)

    return np.clip(rng.uniform(20, 80, hours), 0, 100)


def generate_hourly_memory(cpu: np.ndarray, label: str, rng: np.random.Generator) -> np.ndarray:
    if label == "Zombie":
        return np.clip(rng.uniform(0.5, 5, len(cpu)), 0, 100)
    corr_factor = rng.uniform(0.4, 0.8)
    noise = rng.normal(0, 5, len(cpu))
    mem = cpu * corr_factor + rng.uniform(10, 30) + noise
    return np.clip(mem, 1, 98)


def generate_network(cpu: np.ndarray, label: str, rng: np.random.Generator):
    if label == "Zombie":
        net_in  = np.clip(rng.uniform(0, 0.5, len(cpu)), 0, None)
        net_out = np.clip(rng.uniform(0, 0.3, len(cpu)), 0, None)
    elif label == "Idle":
        net_in  = np.clip(rng.uniform(0, 5, len(cpu)), 0, None)
        net_out = np.clip(rng.uniform(0, 3, len(cpu)), 0, None)
    else:
        scale = cpu / 100.0
        net_in  = np.clip(scale * rng.uniform(50, 500, len(cpu)) + rng.normal(0, 5, len(cpu)), 0, None)
        net_out = np.clip(scale * rng.uniform(20, 300, len(cpu)) + rng.normal(0, 3, len(cpu)), 0, None)
    return net_in, net_out


def generate_dataset(num_days: int = 30) -> pd.DataFrame:
    hours = num_days * 24
    start_dt = datetime(2024, 3, 1)
    timestamps = [start_dt + timedelta(hours=i) for i in range(hours)]

    rows = []
    vm_id = 1

    for label, count, instance_options in VM_PROFILES:
        for _ in range(count):
            rng = np.random.default_rng(vm_id * 7 + 13)
            instance_type = rng.choice(instance_options)
            region = rng.choice(REGIONS)
            monthly_cost = INSTANCE_TYPES[instance_type]["monthly_cost"]

            cpu  = generate_hourly_cpu(label, hours, rng)
            mem  = generate_hourly_memory(cpu, label, rng)
            net_in, net_out = generate_network(cpu, label, rng)

            for i in range(hours):
                rows.append({
                    "timestamp":         timestamps[i].strftime("%Y-%m-%d %H:%M:%S"),
                    "instance_id":       f"VM_{vm_id:03d}",
                    "instance_type":     instance_type,
                    "region":            region,
                    "cpu_utilization":   round(float(cpu[i]),    2),
                    "memory_utilization":round(float(mem[i]),    2),
                    "network_in":        round(float(net_in[i]), 3),
                    "network_out":       round(float(net_out[i]),3),
                    "monthly_cost":      monthly_cost,
                    "ground_truth_label":label,
                })
            vm_id += 1

    df = pd.DataFrame(rows)
    return df


if __name__ == "__main__":
    print("Generating synthetic cloud VM dataset...")
    df = generate_dataset(num_days=30)
    out_path = os.path.join(os.path.dirname(__file__), "raw_vm_data.csv")
    df.to_csv(out_path, index=False)
    print(f"Saved {len(df):,} rows → {out_path}")
    print(f"VMs: {df['instance_id'].nunique()} | Labels: {df['ground_truth_label'].value_counts().to_dict()}")
