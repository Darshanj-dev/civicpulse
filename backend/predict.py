"""Hidden-test predictions (offline, keeps row order and IDs, no retraining).

Usage:  python predict.py --input hidden.csv --output predictions.csv [--id-col id] [--text-col text] [--mode classical]
"""
import argparse
import sys

import pandas as pd

import classify
import nlp

OUT_COLUMNS = ["id", "department", "urgency", "hazard", "location"]


def safe_cell(v: str) -> str:
    """Stop spreadsheet formula injection when the CSV is opened in Excel/Sheets."""
    return "'" + v if v[:1] in ("=", "+", "-", "@") else v


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--input", required=True)
    ap.add_argument("--output", required=True)
    ap.add_argument("--id-col", default="id")
    ap.add_argument("--text-col", default="text")
    ap.add_argument("--mode", default="classical", choices=["classical", "transformer"])
    args = ap.parse_args()

    if args.mode == "transformer":
        sys.exit("Transformer model not available yet. Train it (Colab notebook) first. Nothing written.")
    if classify.load() is None:
        sys.exit("No trained model at models/classical.joblib. Run train.py first. Nothing written.")

    df = pd.read_csv(args.input, dtype=str, keep_default_na=False)
    for col in (args.id_col, args.text_col):
        if col not in df.columns:
            sys.exit(f"Missing column '{col}'. Found: {list(df.columns)}. Nothing written.")

    rows = []
    for _, r in df.iterrows():
        a = nlp.analyze(r[args.text_col])
        p = classify.predict(a["normalized_text"])
        rows.append({
            "id": safe_cell(str(r[args.id_col])),
            "department": p["department"]["label"],
            "urgency": p["urgency"]["label"],
            "hazard": int(a["safety"]["hazard"]),
            "location": a["location"]["name"] or "",
        })
    out = pd.DataFrame(rows, columns=OUT_COLUMNS)
    if len(out) != len(df):
        sys.exit("Row count mismatch. Nothing written.")
    out.to_csv(args.output, index=False)
    print(f"Wrote {len(out)} rows to {args.output}")


if __name__ == "__main__":
    main()
