"""
  1. Generate synthetic data
  2. Feature engineering
  3. Rule-based detection
  4. Isolation Forest ML detection
  5. Risk scoring + cost leakage
  6. LLM recommendations
  7. Save final_results.csv
  8. Print evaluation report
"""

import os
import sys
import argparse
import pandas as pd


ROOT = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, ROOT)

from data.generate_data       import generate_dataset
from data.feature_engineering import engineer_features
from models.rule_detector     import run_rule_detection
from models.ml_detector       import train_isolation_forest, get_anomaly_scores
from models.risk_scoring      import add_risk_and_leakage
from models.evaluate          import evaluate
from utils.llm_advisor        import generate_recommendations

DATA_DIR    = os.path.join(ROOT, "data")
OUTPUT_DIR  = os.path.join(ROOT, "outputs")
RAW_CSV     = os.path.join(DATA_DIR,   "raw_vm_data.csv")
FEAT_CSV    = os.path.join(DATA_DIR,   "features.csv")
RESULTS_CSV = os.path.join(OUTPUT_DIR, "final_results.csv")
EVAL_TXT    = os.path.join(OUTPUT_DIR, "evaluation_report.txt")

os.makedirs(OUTPUT_DIR, exist_ok=True)


def run_pipeline(
    regenerate: bool = False,
    use_llm:    bool = True,
    skip_llm:   bool = False,
):
    print("\n" + "="*60)
    print("  CLOUD COST LEAK DETECTOR — PIPELINE START")
    print("="*60)

    # ── Step 1: Data generation ─────────────────────────────────────────
    if regenerate or not os.path.exists(RAW_CSV):
        print("\n[Step 1] Generating synthetic dataset...")
        df_raw = generate_dataset(num_days=30)
        df_raw.to_csv(RAW_CSV, index=False)
        print(f"  → {len(df_raw):,} rows, {df_raw['instance_id'].nunique()} VMs saved to {RAW_CSV}")
    else:
        print(f"\n[Step 1] Loading existing dataset from {RAW_CSV}")
        df_raw = pd.read_csv(RAW_CSV)
        print(f"  → {len(df_raw):,} rows, {df_raw['instance_id'].nunique()} VMs")

    # ── Step 2: Feature engineering ──────────────────────────────────────
    print("\n[Step 2] Engineering features...")
    df_feat = engineer_features(df_raw)
    df_feat.to_csv(FEAT_CSV, index=False)
    print(f"  → {len(df_feat)} VM feature rows saved to {FEAT_CSV}")

    # ── Step 3: Rule-based detection ─────────────────────────────────────
    print("\n[Step 3] Running rule-based detection...")
    df = run_rule_detection(df_feat)
    rule_acc = (df["predicted_label"] == df["ground_truth_label"]).mean()
    print(f"  → Rule-based accuracy: {rule_acc:.2%}")
    print(f"  → Predictions: {df['predicted_label'].value_counts().to_dict()}")

    # ── Step 4: Isolation Forest ─────────────────────────────────────────
    print("\n[Step 4] Training Isolation Forest...")
    model, scaler = train_isolation_forest(df)
    df = get_anomaly_scores(df, model, scaler)
    print(f"  → ML flagged {df['ml_anomaly_flag'].sum()} / {len(df)} VMs as anomalous")

    # ── Step 5: Risk scores + cost leakage ───────────────────────────────
    print("\n[Step 5] Computing risk scores and cost leakage...")
    df = add_risk_and_leakage(df)
    total_cost    = df["monthly_cost"].sum()
    total_leakage = df["estimated_monthly_leakage"].sum()
    print(f"  → Total monthly cost    : ${total_cost:,.2f}")
    print(f"  → Estimated leakage     : ${total_leakage:,.2f} ({total_leakage/total_cost*100:.1f}%)")
    print(f"  → Risk tiers: {df['risk_tier'].value_counts().to_dict()}")

    # ── Step 6: LLM recommendations ──────────────────────────────────────
    if not skip_llm:
        print("\n[Step 6] Generating LLM recommendations...")
        print("  (Make sure LM Studio is running with a model loaded on port 1234)")
        df = generate_recommendations(df, use_llm=use_llm)
    else:
        print("\n[Step 6] Skipping LLM (--skip-llm flag set)")
        df["llm_recommendation"] = "LLM skipped"

    # ── Step 7: Save results ─────────────────────────────────────────────
    print(f"\n[Step 7] Saving results...")
    df.to_csv(RESULTS_CSV, index=False)
    print(f"  → Final results saved to {RESULTS_CSV}")

    # ── Step 8: Evaluation ───────────────────────────────────────────────
    print("\n[Step 8] Evaluation Report:")
    evaluate(df, save_path=EVAL_TXT)

    print("\n" + "="*60)
    print("  PIPELINE COMPLETE — Run `streamlit run dashboard.py` to view")
    print("="*60 + "\n")
    return df


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Cloud Cost Leak Detector Pipeline")
    parser.add_argument("--regenerate", action="store_true",
                        help="Force re-generation of synthetic data")
    parser.add_argument("--skip-llm", action="store_true",
                        help="Skip LLM recommendation step")
    args = parser.parse_args()

    run_pipeline(
        regenerate=args.regenerate,
        use_llm=not args.skip_llm,
        skip_llm=args.skip_llm,
    )
