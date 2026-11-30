"""PS2 hidden-test predictions: department, urgency, entities (+ stretch: citizen reply).

The hidden test is scored on department macro-F1, urgency accuracy and entity F1.
Offline, keeps row order and IDs, never retrains, never looks at answer columns.

Usage:
  python predict.py --input hidden.csv --output predictions.csv
  python predict.py --input hidden.csv --output predictions.csv --columns id,department,urgency,entities,reply
  python predict.py --input hidden.csv --output predictions.csv --entity-format pipe     # TYPE:text|TYPE:text

hybrid (default): model prediction corrected by transparent safety rules
  1. active hazard (negation-aware)          -> urgency CRITICAL, ELECTRICITY if electrical
  2. hazard words negated/resolved           -> never CRITICAL; if the only electrical words were
                                                negated, use the other issue's department
  3. low model confidence + clear issue word -> that issue's department
classical: TF-IDF + logistic regression only.

Entities: LOCATION, ISSUE, DURATION, HAZARD, written in the citizen's own script (Kannada stays Kannada),
with character offsets into the input text.
"""
import argparse
import json
import sys
from collections import Counter

import pandas as pd

import classify
import kannada
import nlp
import reply

DEPARTMENTS = {"ROADS", "WASTE", "WATER", "DRAINAGE", "STREETLIGHT", "ELECTRICITY", "PUBLIC_HEALTH", "OTHER_REVIEW"}
URGENCIES = {"LOW", "MEDIUM", "HIGH", "CRITICAL", "UNKNOWN"}
TEXT_NAMES = ["text", "complaint", "description", "message", "post", "tweet", "content", "body", "grievance"]
ID_NAMES = ["id", "record_id", "complaint_id", "row_id", "uid", "post_id"]
ELECTRIC_WORDS = ("wire", "current", "electric", "shock", "sparking", "transformer", "ತಂತಿ")
LOW_CONFIDENCE = 0.45
ALL_COLUMNS = ["id", "department", "urgency", "entities", "location", "hazard", "reply", "reply_language",
               "department_confidence", "rule_applied"]


def safe_cell(v) -> str:
    """Stop spreadsheet formula injection when the CSV is opened in Excel/Sheets."""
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


def entities_for(raw: str, a: dict):
    """Entities in the citizen's own script with offsets into the raw input text."""
    text = a["redacted_text"]
    roman, omap = kannada.romanize_map(text)
    issues = []  # join neighbouring ISSUE words: "current" + "wire" -> "current wire"
    for e in sorted((e for e in a["entities"] if e["label"] == "ISSUE"), key=lambda e: e["start"]):
        if issues and roman[issues[-1]["end"]:e["start"]].strip() == "":
            issues[-1] = {**issues[-1], "end": max(issues[-1]["end"], e["end"])}
        else:
            issues.append(dict(e))
    merged = sorted(issues + [e for e in a["entities"] if e["label"] != "ISSUE"], key=lambda e: e["start"])
    out, seen, cursor = [], set(), 0
    for e in merged:
        surface = kannada.original_span(text, omap, e["start"], e["end"]).strip()
        key = (e["label"], surface.lower())
        if not surface or key in seen:
            continue
        seen.add(key)
        start = raw.find(surface, cursor)
        if start < 0:
            start = raw.find(surface)
        item = {"type": e["label"], "text": surface}
        if start >= 0:
            item.update(start=start, end=start + len(surface))
            cursor = start
        out.append(item)
    return out


def predict_one(raw: str, mode: str):
    raw = raw if isinstance(raw, str) else ""
    a = nlp.analyze(raw if raw.strip() else " ")
    p = classify.predict(a["normalized_text"])
    dept, urg = p["department"]["label"], p["urgency"]["label"]
    conf = p["department"]["confidence"]
    rules = []
    if mode == "hybrid":
        safety = a["safety"]
        _, issues = nlp.find_entities(a["romanized_text"], nlp.find_locations(a["romanized_text"]))
        negated = not safety["hazard"] and "negated/resolved" in (safety.get("reason") or "")
        if safety["hazard"]:
            if urg != "CRITICAL":
                urg = "CRITICAL"
                rules.append("hazard->CRITICAL")
            if dept != "ELECTRICITY" and any(w in (raw + " " + a["romanized_text"]).lower() for w in ELECTRIC_WORDS):
                dept = "ELECTRICITY"
                rules.append("hazard->ELECTRICITY")
        elif negated or nlp.RESOLVED.search(a["romanized_text"]):
            if urg == "CRITICAL":
                urg = "LOW"
                rules.append("resolved hazard->not CRITICAL")
            other = [d for _, d in issues if d != "ELECTRICITY"]
            if dept == "ELECTRICITY" and other:
                dept = other[0]
                rules.append(f"negated wire->{other[0]}")
        elif conf < LOW_CONFIDENCE and issues and issues[0][1] != dept:
            dept = issues[0][1]
            rules.append(f"low confidence->keyword {issues[0][0]}")
    r = reply.draft(a, department=dept, urgency=urg)
    return {
        "department": dept,
        "urgency": urg,
        "entities": entities_for(raw, a),
        "location": a["location"]["name"] or "",
        "hazard": int(bool(a["safety"]["hazard"])),
        "reply": r["text"],
        "reply_language": r["language"],
        "department_confidence": round(conf, 4),
        "rule_applied": ",".join(rules),
    }


def format_entities(ents, fmt):
    if fmt == "pipe":
        return "|".join(f"{e['type']}:{e['text']}" for e in ents)
    return json.dumps(ents, ensure_ascii=False)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--input", required=True)
    ap.add_argument("--output", required=True)
    ap.add_argument("--id-col")
    ap.add_argument("--text-col")
    ap.add_argument("--mode", default="hybrid", choices=["hybrid", "classical"])
    ap.add_argument("--columns", default="id,department,urgency,entities,reply")
    ap.add_argument("--entity-format", default="json", choices=["json", "pipe"])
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
    for i, row in enumerate(df.to_dict("records")):
        pred = predict_one(row[text_col], args.mode)
        pred["id"] = safe_cell(row[id_col]) if id_col else str(i + 1)
        rows.append(pred)

    out = pd.DataFrame(rows)
    out["entities"] = out["entities"].map(lambda e: format_entities(e, args.entity_format))
    out["reply"] = out["reply"].map(safe_cell)
    out = out[out_cols]
    if len(out) != len(df):
        sys.exit("Row count mismatch. Nothing written.")
    if "department" in out and not out["department"].isin(DEPARTMENTS).all():
        sys.exit("Unexpected department label. Nothing written.")
    if "urgency" in out and not out["urgency"].isin(URGENCIES).all():
        sys.exit("Unexpected urgency label. Nothing written.")
    out.to_csv(args.output, index=False)

    print(f"Wrote {len(out)} rows to {args.output} (mode={args.mode}, text='{text_col}', "
          f"id={'row number' if id_col is None else repr(id_col)})")
    print("Departments:", dict(Counter(r["department"] for r in rows).most_common()))
    print("Urgency:", dict(Counter(r["urgency"] for r in rows).most_common()))
    print("Entities:", dict(Counter(e["type"] for r in rows for e in r["entities"]).most_common()))
    print("Reply language:", dict(Counter(r["reply_language"] for r in rows).most_common()))
    if args.mode == "hybrid":
        print(f"Rules changed {sum(1 for r in rows if r['rule_applied'])} of {len(rows)} predictions")


if __name__ == "__main__":
    main()
