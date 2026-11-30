"""Hidden-test predictions: offline, keeps row order and IDs, never retrains.

Usage:
  python predict.py --input hidden.csv --output predictions.csv
  python predict.py --input hidden.csv --output predictions.csv --mode classical
  python predict.py --input hidden.csv --output predictions.csv --columns id,department,urgency

hybrid (default): model prediction corrected by two transparent rules:
  1. active hazard (negation-aware) -> urgency CRITICAL, ELECTRICITY if electrical
  2. low model confidence + clear issue keyword -> that issue's department
classical: TF-IDF + logistic regression only.
CSV or TSV accepted; text/id columns auto-detected; empty rows still predicted.
"""
import argparse
import sys
from collections import Counter

import pandas as pd

import classify
import nlp

DEPARTMENTS = {"ROADS", "WASTE", "WATER", "DRAINAGE", "STREETLIGHT", "ELECTRICITY", "PUBLIC_HEALTH", "OTHER_REVIEW"}
URGENCIES = {"LOW", "MEDIUM", "HIGH", "CRITICAL", "UNKNOWN"}
TEXT_NAMES = ["text", "complaint", "description", "message", "post", "tweet", "content", "body", "grievance"]
ID_NAMES = ["id", "record_id", "complaint_id", "row_id", "uid"]
ELECTRIC_WORDS = ("wire", "current", "electric", "shock", "sparking", "transformer", "ತಂತಿ")
LOW_CONFIDENCE = 0.45
ALL_COLUMNS = ["id", "department", "urgency", "hazard", "location", "department_confidence", "rule_applied"]


def safe_cell(v) -> str:
    v = "" if v is None else str(v)
    return "'" + v if v[:1] in ("=", "+", "-", "@") else v


def find_column(columns, wanted, names):
    if wanted:
        if wanted not in columns:
            sys.exit(f"Column '{wanted}' not found. Columns are: {list(columns)}. Nothing written.")
        return wanted
    lower = {c.lower().strip(): c for c in columns}
    for n in names:
        if n in lower:
            return lower[n]
    return None


def predict_one(text, mode):
    text = text if isinstance(text, str) else ""
    a = nlp.analyze(text) if text.strip() else nlp.analyze(" ")
    p = classify.predict(a["normalized_text"])
    dept, urg = p["department"]["label"], p["urgency"]["label"]
    conf = p["department"]["confidence"]
    rule = ""
    if mode == "hybrid":
        hazard = bool(a["safety"]["hazard"])
        _, issues = nlp.find_entities(a["romanized_text"], nlp.find_locations(a["romanized_text"]))
        if hazard:
            urg = "CRITICAL"
            rule = "hazard->CRITICAL"
            if any(w in (text + " " + a["romanized_text"]).lower() for w in ELECTRIC_WORDS):
                dept = "ELECTRICITY"
                rule += ",ELECTRICITY"
        elif conf < LOW_CONFIDENCE and issues:
            lex_dept = issues[0][1]
            if lex_dept != dept:
                dept = lex_dept
                rule = f"low confidence->keyword {issues[0][0]}"
    return {
        "department": dept,
        "urgency": urg,
        "hazard": int(bool(a["safety"]["hazard"])),
        "location": a["location"]["name"] or "",
        "department_confidence": round(conf, 4),
        "rule_applied": rule,
    }


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--input", required=True)
    ap.add_argument("--output", required=True)
    ap.add_argument("--id-col")
    ap.add_argument("--text-col")
    ap.add_argument("--mode", default="hybrid", choices=["hybrid", "classical"])
    ap.add_argument("--columns", default="id,department,urgency,hazard,location")
    args = ap.parse_args()

    if classify.load() is None:
        sys.exit("No trained model at models/classical.joblib. Run train.py first. Nothing written.")
    out_cols = [c.strip() for c in args.columns.split(",") if c.strip()]
    unknown = [c for c in out_cols if c not in ALL_COLUMNS]
    if unknown:
        sys.exit(f"Unknown output columns {unknown}. Choose from {ALL_COLUMNS}. Nothing written.")
    try:
        df = pd.read_csv(args.input, dtype=str, keep_default_na=False, sep=None, engine="python")
    except Exception as e:
        sys.exit(f"Could not read {args.input}: {e}. Nothing written.")
    text_col = find_column(df.columns, args.text_col, TEXT_NAMES)
    if text_col is None:
        sys.exit(f"No text column found. Columns are: {list(df.columns)}. Use --text-col NAME. Nothing written.")
    id_col = find_column(df.columns, args.id_col, ID_NAMES)

    rows = []
    for i, r in enumerate(df.itertuples(index=False)):
        row = dict(zip(df.columns, r))
        pred = predict_one(row[text_col], args.mode)
        pred["id"] = safe_cell(row[id_col]) if id_col else str(i + 1)
        rows.append(pred)

    out = pd.DataFrame(rows)[out_cols]
    if len(out) != len(df):
        sys.exit("Row count mismatch. Nothing written.")
    if "department" in out and not out["department"].isin(DEPARTMENTS).all():
        sys.exit("Unexpected department label. Nothing written.")
    if "urgency" in out and not out["urgency"].isin(URGENCIES).all():
        sys.exit("Unexpected urgency label. Nothing written.")
    out.to_csv(args.output, index=False)

    print(f"Wrote {len(out)} rows to {args.output} (mode={args.mode}, text='{text_col}', "
          f"id={'row number' if id_col is None else repr(id_col)})")
    if "department" in out:
        print("Departments:", dict(Counter(out["department"]).most_common()))
    if "urgency" in out:
        print("Urgency:", dict(Counter(out["urgency"]).most_common()))
    if args.mode == "hybrid":
        print(f"Rules changed {sum(1 for r in rows if r['rule_applied'])} of {len(rows)} predictions")


if __name__ == "__main__":
    main()
