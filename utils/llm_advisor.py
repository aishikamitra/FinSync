import json
import os
import time
import hashlib
import pandas as pd
import requests

LM_STUDIO_URL = "http://127.0.0.1:1234/v1/chat/completions"

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DATA_DIR = os.path.join(BASE_DIR, "..", "data")
CACHE_PATH = os.path.join(DATA_DIR, "llm_cache.json")


def _cache_key(vm_dict: dict) -> str:
    payload = json.dumps(vm_dict, sort_keys=True)
    return hashlib.md5(payload.encode()).hexdigest()


def _load_cache() -> dict:
    if os.path.exists(CACHE_PATH):
        with open(CACHE_PATH, "r", encoding="utf-8") as f:
            return json.load(f)
    return {}


def _save_cache(cache: dict):
    os.makedirs(os.path.dirname(CACHE_PATH), exist_ok=True)
    with open(CACHE_PATH, "w", encoding="utf-8") as f:
        json.dump(cache, f, indent=2)


def _make_vm_dict(row) -> dict:
    return {
        "instance_id": str(row["instance_id"]),
        "instance_type": str(row["instance_type"]),
        "region": str(row["region"]),
        "cpu_mean": round(float(row.get("cpu_mean", 0.0)), 1),
        "memory_mean": round(float(row.get("memory_mean", 0.0)), 1),
        "idle_hour_pct": round(float(row.get("idle_hour_pct", 0.0)), 1),
        "monthly_cost": round(float(row.get("monthly_cost", 0.0)), 2),
        "predicted_label": str(row.get("predicted_label", "Healthy")),
        "risk_score": round(float(row.get("risk_score", 0.0)), 1),
        "risk_tier": str(row.get("risk_tier", "Healthy")),
        "estimated_monthly_leakage": round(float(row.get("estimated_monthly_leakage", 0.0)), 2),
        "leakage_pct": round(float(row.get("leakage_pct", 0.0)), 1),
        "recommended_action": str(row.get("recommended_action", "No action required")),
    }


def build_prompt(vm: dict) -> str:
    return f"""
VM ID: {vm['instance_id']}
Instance Type: {vm['instance_type']}
Region: {vm['region']}
Label: {vm['predicted_label']}
Risk: {vm['risk_score']}/100
Risk Tier: {vm['risk_tier']}
CPU Mean: {vm['cpu_mean']}%
Memory Mean: {vm['memory_mean']}%
Idle Hours: {vm['idle_hour_pct']}%
Monthly Cost: ${vm['monthly_cost']}
Monthly Leakage: ${vm['estimated_monthly_leakage']}
Leakage Percentage: {vm['leakage_pct']}%
Recommended Action: {vm['recommended_action']}

Write exactly 2 short professional FinOps sentences.
Use only the values above.
Mention the action and monthly saving if leakage is greater than 0.
Do not use markdown.
Do not show reasoning.
"""


def clean_llm_response(text: str) -> str:
    if not text:
        return "LLM recommendation could not be generated."

    text = text.replace("ANSWER:", "").strip()
    text = text.replace("```", "").strip()

    lines = [
        line.strip()
        for line in text.splitlines()
        if line.strip()
    ]

    cleaned = " ".join(lines)

    if len(cleaned) > 600:
        cleaned = cleaned[:600].strip() + "..."

    return cleaned


def query_llm(prompt: str, max_retries: int = 1) -> str:
    payload = {
        "model": "local-model",
        "messages": [
            {
                "role": "system",
                "content": (
                    "You are a concise cloud FinOps advisor. "
                    "Reply with only the final recommendation. "
                    "No reasoning. No analysis. No markdown."
                ),
            },
            {
                "role": "user",
                "content": prompt,
            },
        ],
        "temperature": 0.2,
        "max_tokens": 90,
        "stream": False,
    }

    last_error = None

    for attempt in range(max_retries + 1):
        try:
            response = requests.post(
                LM_STUDIO_URL,
                json=payload,
                timeout=35
            )

            response.raise_for_status()
            data = response.json()

            raw = data["choices"][0]["message"].get("content", "").strip()

            if raw:
                return clean_llm_response(raw)

            last_error = "Empty response from model"

        except Exception as e:
            last_error = e
            time.sleep(1)

    return f"LLM recommendation could not be generated. Error: {last_error}"


def generate_recommendations(df: pd.DataFrame, use_llm: bool = True) -> pd.DataFrame:
    df = df.copy()

    if not use_llm:
        df["llm_recommendation"] = (
            "LLM recommendation not generated. Enable LLM recommendations from the sidebar."
        )
        return df

    cache = _load_cache()
    recommendations = []
    total = len(df)

    for idx, row in df.iterrows():
        vm_dict = _make_vm_dict(row)
        key = _cache_key(vm_dict)

        cached_value = cache.get(key)

        if cached_value and "timed out" not in cached_value.lower():
            recommendation = cached_value
        else:
            prompt = build_prompt(vm_dict)

            print(
                f"[{idx + 1}/{total}] Generating LLM recommendation for "
                f"{vm_dict['instance_id']}..."
            )

            recommendation = query_llm(prompt)

            cache[key] = recommendation
            _save_cache(cache)

        recommendations.append(recommendation)

    df["llm_recommendation"] = recommendations
    return df


if __name__ == "__main__":
    input_path = os.path.join(DATA_DIR, "final_results.csv")

    if not os.path.exists(input_path):
        raise FileNotFoundError(
            "final_results.csv not found. Run risk_scoring.py first."
        )

    df = pd.read_csv(input_path)

    print("Generating faster LLM recommendations for all VMs...")
    df = generate_recommendations(df, use_llm=True)

    df.to_csv(input_path, index=False)

    print(f"Updated final results saved -> {input_path}")

    print(
        df[
            [
                "instance_id",
                "predicted_label",
                "risk_score",
                "recommended_action",
                "llm_recommendation",
            ]
        ].to_string(index=False)
    )