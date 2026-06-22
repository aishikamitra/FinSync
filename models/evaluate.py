"""
Computes accuracy, precision, recall, F1 and confusion matrix.
Saves evaluation tables to outputs/evaluation_report.txt
"""

import pandas as pd
import os
from sklearn.metrics import (
    classification_report,
    confusion_matrix,
    accuracy_score,
    f1_score,
)

LABEL_ORDER = ["Healthy", "Bursty", "DevBox", "Oversized", "Idle", "Zombie"]


def evaluate(df: pd.DataFrame, save_path: str = None) -> dict:
    y_true = df["ground_truth_label"]
    y_pred = df["predicted_label"]

    acc = accuracy_score(y_true, y_pred)
    f1_mac = f1_score(y_true, y_pred, average="macro", zero_division=0)
    f1_wtd = f1_score(y_true, y_pred, average="weighted", zero_division=0)

    report_dict = classification_report(
        y_true,
        y_pred,
        labels=LABEL_ORDER,
        zero_division=0,
        output_dict=True,
    )

    report_df = pd.DataFrame(report_dict).transpose()
    report_df = report_df.reset_index()
    report_df = report_df.rename(columns={"index": "Class"})
    report_df = report_df.round(3)

    cm = confusion_matrix(y_true, y_pred, labels=LABEL_ORDER)
    cm_df = pd.DataFrame(cm, index=LABEL_ORDER, columns=LABEL_ORDER)

    fp = {}
    fn = {}

    for lbl in LABEL_ORDER:
        tp = cm_df.loc[lbl, lbl]
        fp[lbl] = int(cm_df[lbl].sum() - tp)
        fn[lbl] = int(cm_df.loc[lbl].sum() - tp)

    print("\nClassification Report:")
    print(report_df.to_string(index=False))

    print("\nConfusion Matrix:")
    print(cm_df.to_string())

    if save_path:
        os.makedirs(os.path.dirname(save_path), exist_ok=True)
        report_df.to_csv(save_path, index=False, encoding="utf-8")
        print(f"\nReport saved → {save_path}")

    return {
        "accuracy": acc,
        "f1_macro": f1_mac,
        "f1_weighted": f1_wtd,
        "classification_report": report_df,
        "confusion_matrix": cm_df,
        "fp": fp,
        "fn": fn,
    }


if __name__ == "__main__":
    results_path = os.path.join(
        os.path.dirname(__file__), "..", "data", "final_results.csv"
    )

    if not os.path.exists(results_path):
        print("Run risk_scoring.py first to generate data/final_results.csv")
    else:
        df = pd.read_csv(results_path)

        evaluate(
            df,
            save_path=os.path.join(
                os.path.dirname(__file__),
                "..",
                "outputs",
                "evaluation_report.txt",
            ),
        )