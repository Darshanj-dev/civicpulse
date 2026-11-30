"""Grade predictions exactly on the PS2 hidden-test metrics:
  department macro-F1 · urgency accuracy · entity F1

Usage:  python score.py --pred predictions.csv --gold mock/mock_hidden_gold.csv

Entity columns may be JSON ([{"type": "LOCATION", "text": "Hebbal"}, ...]) or TYPE:text|TYPE:text.
Entity F1 is micro-averaged over (type, text) pairs. Only entity types that appear in the answers are
scored. "strict" needs the exact text (case-insensitive); "partial" also accepts one text inside the
other (e.g. "Majestic" vs "Majestic bus stand").
"""
import argparse
import json
import sys
from collections import Counter

import pandas as pd
from sklearn.metrics import accuracy_score, f1_score


def parse_entities(cell):
    cell = (cell or "").strip()
    if not cell:
        return []
    if cell.startswith("'"):
        cell = cell[1:]
    if cell.startswith("["):
        return [(str(e.get("type", "")).upper(), str(e.get("text", "")).strip()) for e in json.loads(cell)]
    out = []
    for part in cell.split("|"):
        if ":" in part:
            t, x = part.split(":", 1)
            out.append((t.strip().upper(), x.strip()))
    return out


def match(gold, pred, partial):
    """Greedy one-to-one matching. Returns number of matched pairs."""
    used, hits = set(), 0
    for gt, gx in gold:
        for j, (pt, px) in enumerate(pred):
            if j in used or gt != pt:
                continue
            g, p = gx.lower(), px.lower()
            if g == p or (partial and (g in p or p in g)):
                used.add(j)
                hits += 1
                break
    return hits


def prf(tp, n_pred, n_gold):
    p = tp / n_pred if n_pred else 0.0
    r = tp / n_gold if n_gold else 0.0
    return p, r, (2 * p * r / (p + r) if p + r else 0.0)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--pred", required=True)
    ap.add_argument("--gold", required=True)
    ap.add_argument("--id-col", default="id")
    args = ap.parse_args()

    pred = pd.read_csv(args.pred, dtype=str, keep_default_na=False)
    gold = pd.read_csv(args.gold, dtype=str, keep_default_na=False)
    if len(pred) != len(gold):
        sys.exit(f"Row count differs: {len(pred)} predictions vs {len(gold)} answers")
    m = gold.merge(pred, on=args.id_col, suffixes=("_gold", "_pred"))
    if len(m) != len(gold):
        sys.exit(f"Only {len(m)} of {len(gold)} ids matched. Check the id column.")

    print(f"Scored {len(m)} rows\n")
    print(f"{'metric':<28}{'score':>8}")
    if "department" in gold and "department" in pred:
        g, p = m["department_gold"], m["department_pred"]
        print(f"{'Department macro-F1':<28}{f1_score(g, p, average='macro', zero_division=0):>8.3f}")
    if "urgency" in gold and "urgency" in pred:
        print(f"{'Urgency accuracy':<28}{accuracy_score(m['urgency_gold'], m['urgency_pred']):>8.3f}")

    wrong_ents = []
    if "entities" in gold and "entities" in pred:
        golds = [parse_entities(x) for x in m["entities_gold"]]
        types = {t for g in golds for t, _ in g}
        preds = [[e for e in parse_entities(x) if e[0] in types] for x in m["entities_pred"]]
        n_gold, n_pred = sum(map(len, golds)), sum(map(len, preds))
        for partial, name in ((False, "Entity F1 (strict)"), (True, "Entity F1 (partial)")):
            tp = sum(match(g, p, partial) for g, p in zip(golds, preds))
            print(f"{name:<28}{prf(tp, n_pred, n_gold)[2]:>8.3f}")
        print(f"\nEntity F1 by type (strict), scored types: {sorted(types)}")
        for t in sorted(types):
            gt = [[e for e in g if e[0] == t] for g in golds]
            pt = [[e for e in p if e[0] == t] for p in preds]
            tp = sum(match(g, p, False) for g, p in zip(gt, pt))
            pr, rc, f = prf(tp, sum(map(len, pt)), sum(map(len, gt)))
            print(f"  {t:<10} P {pr:.2f}  R {rc:.2f}  F1 {f:.2f}")
        for rid, g, p in zip(m[args.id_col], golds, preds):
            if Counter((t, x.lower()) for t, x in g) != Counter((t, x.lower()) for t, x in p):
                wrong_ents.append((rid, g, p))

    for t in ("department", "urgency"):
        if t in gold and t in pred:
            wrong = m[m[t + "_gold"] != m[t + "_pred"]]
            print(f"\nWrong {t} ({len(wrong)}):")
            for _, r in wrong.iterrows():
                print(f"  {r[args.id_col]}: said {r[t + '_pred']}, answer {r[t + '_gold']} | {str(r.get('text', ''))[:55]}")
    if wrong_ents:
        print(f"\nRows with any entity difference ({len(wrong_ents)}), first 8:")
        for rid, g, p in wrong_ents[:8]:
            print(f"  {rid}: answer {g}\n       said   {p}")


if __name__ == "__main__":
    main()
