"""Train the classical models from data/labels.csv (only rows with status == final).

Usage:  python train.py            # train + validation metrics
        python train.py --final-test   # ALSO report held-out test metrics (run once, at the end)
"""
import argparse
import json
from pathlib import Path

import joblib
import pandas as pd
from sklearn.metrics import accuracy_score, classification_report, f1_score
from sklearn.model_selection import train_test_split

import classify
import nlp

ROOT = Path(__file__).parent
SEED = 42


def split(df):
    strat = df["department"] if df["department"].value_counts().min() >= 3 else None
    train, rest = train_test_split(df, test_size=0.30, random_state=SEED, stratify=strat)
    strat_rest = rest["department"] if strat is not None and rest["department"].value_counts().min() >= 2 else None
    val, test = train_test_split(rest, test_size=0.50, random_state=SEED, stratify=strat_rest)
    return train, val, test


def scores(y_true, y_pred):
    return {
        "macro_f1": round(f1_score(y_true, y_pred, average="macro", zero_division=0), 4),
        "accuracy": round(accuracy_score(y_true, y_pred), 4),
        "n": int(len(y_true)),
        "report": classification_report(y_true, y_pred, zero_division=0, output_dict=True),
    }


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--labels", default=str(ROOT / "data" / "labels.csv"))
    ap.add_argument("--final-test", action="store_true")
    args = ap.parse_args()

    df = pd.read_csv(args.labels)
    df = df[df["status"].astype(str).str.lower() == "final"].dropna(subset=["text", "department", "urgency"])
    if len(df) < 30:
        raise SystemExit(f"Only {len(df)} final rows. Label more data first (need at least ~30, target 1,000).")
    df["norm"] = df["text"].astype(str).map(nlp.normalize_text)

    train, val, test = split(df)
    models, metrics = {}, {"rows": {"train": len(train), "val": len(val), "test": len(test)}, "seed": SEED}
    for task in classify.TASKS:
        pipe = classify.make_pipeline().fit(train["norm"], train[task])
        models[task] = pipe
        metrics[f"{task}_val"] = scores(val[task], pipe.predict(val["norm"]))
        if args.final_test:
            metrics[f"{task}_test"] = scores(test[task], pipe.predict(test["norm"]))
        print(f"{task}: val macro-F1 = {metrics[f'{task}_val']['macro_f1']}")

    classify.MODEL_PATH.parent.mkdir(exist_ok=True)
    joblib.dump(models, classify.MODEL_PATH)
    (ROOT / "models" / "metrics_classical.json").write_text(json.dumps(metrics, indent=2))
    print("Saved models/classical.joblib and models/metrics_classical.json")


if __name__ == "__main__":
    main()
