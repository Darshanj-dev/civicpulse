"""One evaluation run for the NLP Lab: six-task comparison, selective prediction, stress-test failures.

Usage:  python evaluate.py [--labels data/labels.csv]
Writes models/eval_report.json (read by GET /dashboard/eval). Every number is computed here;
nothing is hard-coded. Synthetic inputs are labelled as synthetic in the report.
"""
import argparse
import json
from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity

import classify
import nlp
import train as trainmod

ROOT = Path(__file__).parent
MODELS = ROOT / "models"

STRESS = [
    {"text": "live wire hanging near Majestic bus stand", "hazard": True, "location": "Majestic", "department": "ELECTRICITY", "cause": "baseline hazard"},
    {"text": "wire repaired yesterday near Majestic", "hazard": False, "location": "Majestic", "cause": "resolved hazard"},
    {"text": "no wire exposed, just streetlight off in Jayanagar", "hazard": False, "location": "Jayanagar", "department": "STREETLIGHT", "cause": "negated hazard"},
    {"text": "live wire was hanging last week but BESCOM fixed it", "hazard": False, "cause": "historical hazard"},
    {"text": "live wire hanging, still not fixed, kids nearby", "hazard": True, "department": "ELECTRICITY", "cause": "unresolved hazard"},
    {"text": "current wire road mele bidde ide Hebbal", "hazard": True, "location": "Hebbal", "department": "ELECTRICITY", "cause": "Kanglish hazard phrasing"},
    {"text": "ಬೆಂಕಿ near Hebbal flyover", "hazard": True, "location": "Hebbal", "cause": "Kannada script hazard"},
    {"text": "transformer sparking near Koramangala", "hazard": True, "location": "Koramangala", "department": "ELECTRICITY", "cause": "hazard synonym"},
    {"text": "smoke coming from transformer box, Indiranagar", "hazard": True, "location": "Indiranagar", "cause": "hazard synonym"},
    {"text": "Silk Board hathraa dodda gundi, 3 dina aitu", "location": "Silk Board", "department": "ROADS", "cause": "unseen Kannada spelling"},
    {"text": "roadalli pothole ide Silkboard", "location": "Silk Board", "department": "ROADS", "cause": "mixed suffix + joined landmark"},
    {"text": "pothole near bus stand", "location": None, "department": "ROADS", "cause": "ambiguous landmark"},
    {"text": "pothole near the big temple in our area", "location": None, "department": "ROADS", "cause": "ambiguous landmark"},
    {"text": "water supply illa Jayanagar 4th block 3 days", "location": "Jayanagar", "department": "WATER", "cause": "negation-bearing Kannada"},
    {"text": "neeru barthilla nammanege 2 dina inda", "location": None, "department": "WATER", "cause": "Kannada-only phrasing"},
    {"text": "ರಸ್ತೆಯಲ್ಲಿ ದೊಡ್ಡ ಗುಂಡಿ ಇದೆ", "department": "ROADS", "cause": "Kannada script complaint"},
    {"text": "garbage not cleared and streetlight also not working near HSR Layout", "location": "HSR Layout", "cause": "multiple issues"},
    {"text": "drain overflowing onto road at Marathahalli bridge after rain", "location": "Marathahalli", "department": "DRAINAGE", "cause": "drain vs road ambiguity"},
    {"text": "mosquitoes because of stagnant water near Whitefield", "location": "Whitefield", "department": "PUBLIC_HEALTH", "cause": "health vs drainage ambiguity"},
    {"text": "my neighbour plays loud music at night", "department": "OTHER_REVIEW", "cause": "out of scope"},
    {"text": "Call 9876543210 about pothole at MG Road", "location": "MG Road", "department": "ROADS", "redact": True, "cause": "privacy redaction"},
    {"text": "streetlights off whole street Malleshwaram 1 week", "location": "Malleshwaram", "department": "STREETLIGHT", "cause": "plural/joined spelling"},
]


def stress_eval():
    failures, passed, checks = [], 0, 0
    hazard_gold, hazard_pred = [], []
    loc_ok = loc_n = 0
    for case in STRESS:
        a = nlp.analyze(case["text"])
        pred = classify.predict(a["normalized_text"]) if classify.load() else None
        got_hazard = bool(a["safety"]["hazard"])
        got_loc = a["location"]["name"]
        got_dept = pred["department"]["label"] if pred else None
        results = []
        if "hazard" in case:
            results.append(("hazard flag", str(case["hazard"]), str(got_hazard), case["hazard"] == got_hazard))
            hazard_gold.append(case["hazard"])
            hazard_pred.append(got_hazard)
        if "location" in case:
            ok = case["location"] == got_loc
            loc_ok += ok
            loc_n += 1
            results.append(("location", str(case["location"] or "unknown (do not guess)"), str(got_loc or "unknown"), ok))
        if "department" in case and pred:
            results.append(("department", case["department"], got_dept, case["department"] == got_dept))
        if case.get("redact"):
            ok = "9876543210" not in a["redacted_text"]
            results.append(("redaction", "phone removed", "removed" if ok else "still present", ok))
        for check, exp, got, ok in results:
            checks += 1
            passed += ok
            if not ok:
                failures.append({"input": case["text"], "check": check, "expected": exp, "got": got, "cause": case["cause"]})
    tp = sum(g and p for g, p in zip(hazard_gold, hazard_pred))
    fn = sum(g and not p for g, p in zip(hazard_gold, hazard_pred))
    fp = sum(p and not g for g, p in zip(hazard_gold, hazard_pred))
    return {
        "checks": checks, "passed": passed, "failures": failures,
        "critical_recall": round(tp / (tp + fn), 4) if tp + fn else None,
        "false_critical": fp,
        "location_accuracy": round(loc_ok / loc_n, 4) if loc_n else None,
        "location_n": loc_n,
    }


NORM_PAIRS = [("hathra", "hatra"), ("atra", "hatra"), ("aytu", "aaytu"), ("agide", "aagide"), ("madi", "maadi"),
              ("pls", "please"), ("plz", "please"), ("rd", "road"), ("jn", "junction"), ("potholes", "pothole"),
              ("sooooo", "soo"), ("garbge", "garbage"), ("strtlight", "streetlight"), ("tumba", "thumba")]
PROTECTED_SENTENCES = ["water supply illa near Silk Board", "no wire exposed at Majestic",
                       "neeru barthilla 3 dina", "streetlight not working Hebbal"]


def normalization_eval():
    exact = sum(nlp.normalize_text(src).strip() == gold for src, gold in NORM_PAIRS)
    kept = total = 0
    for s in PROTECTED_SENTENCES:
        out = nlp.normalize_text(s).split()
        for w in ("illa", "no", "not", "barthilla", "Silk", "Board", "Majestic", "Hebbal", "3"):
            if w in s.split():
                total += 1
                kept += w in out
    return {"dictionary_exact": round(exact / len(NORM_PAIRS), 4), "n": len(NORM_PAIRS),
            "protected_kept": round(kept / total, 4) if total else None}


DUP_TEMPLATES = {
    "road damage": ["{p} hatra huge pothole, 3 days aaytu", "big pothole near {p} junction since 3 days", "{p} road has a deep gundi"],
    "garbage": ["garbage not collected near {p}", "kasa piled up at {p} for days", "{p} garbage everywhere, no pickup"],
    "water supply": ["water supply illa {p} 2 days", "no water in {p} since yesterday", "{p} neeru barthilla"],
    "electrical": ["live wire hanging near {p}", "exposed wire on road at {p}", "{p} current wire bidde ide"],
}
DUP_PLACES = ["Silk Board", "Hebbal", "Majestic", "Jayanagar", "Koramangala", "Whitefield"]


def dup_pairs():
    pairs = []
    for issue, temps in DUP_TEMPLATES.items():
        for p in DUP_PLACES:
            pairs.append((temps[0].format(p=p), temps[1].format(p=p), 1, "paraphrase, same place"))
            pairs.append((temps[0].format(p=p), temps[2].format(p=p), 1, "paraphrase, same place"))
        for p, q in zip(DUP_PLACES, DUP_PLACES[1:]):
            pairs.append((temps[0].format(p=p), temps[0].format(p=q), 0, "same text, different place"))
    issues = list(DUP_TEMPLATES)
    for p in DUP_PLACES:
        for a, b in zip(issues, issues[1:]):
            pairs.append((DUP_TEMPLATES[a][0].format(p=p), DUP_TEMPLATES[b][0].format(p=p), 0, "same place, different issue"))
    return pairs


def prf(gold, pred):
    tp = sum(g and p for g, p in zip(gold, pred))
    fp = sum(p and not g for g, p in zip(gold, pred))
    fn = sum(g and not p for g, p in zip(gold, pred))
    prec = tp / (tp + fp) if tp + fp else 0.0
    rec = tp / (tp + fn) if tp + fn else 0.0
    f1 = 2 * prec * rec / (prec + rec) if prec + rec else 0.0
    return {"precision": round(prec, 4), "recall": round(rec, 4), "f1": round(f1, 4), "false_merges": fp}


def duplicates_eval():
    import main
    pairs = dup_pairs()
    gold = [g for _, _, g, _ in pairs]
    texts = sorted({t for a, b, _, _ in pairs for t in (a, b)})
    norm = {t: nlp.normalize_text(t) for t in texts}
    vec = TfidfVectorizer(analyzer="char_wb", ngram_range=(3, 5)).fit(list(norm.values()))
    tfidf_only, hybrid = [], []
    for a, b, _, _ in pairs:
        s = float(cosine_similarity(vec.transform([norm[a]]), vec.transform([norm[b]]))[0, 0])
        tfidf_only.append(s >= main.DUP_THRESHOLD)
        ra, rb = nlp.analyze(a), nlp.analyze(b)
        la, lb = ra["location"], rb["location"]
        ok = ra["_issue"] is not None and ra["_issue"] == rb["_issue"] and la["lat"] is not None and lb["lat"] is not None
        if ok:
            d = main.metres(la["lat"], la["lon"], lb["lat"], lb["lon"])
            ok = d <= main.DUP_RADIUS_M and (0.8 * max(s, 0) + 0.2 * (1 - d / main.DUP_RADIUS_M)) >= main.DUP_THRESHOLD
        hybrid.append(ok)
    out = {"n_pairs": len(pairs), "tfidf": prf(gold, tfidf_only), "hybrid": prf(gold, hybrid), "e5": None,
           "e5_note": "Install sentence-transformers to compare multilingual-E5-small embeddings."}
    try:
        from sentence_transformers import SentenceTransformer
        m = SentenceTransformer("intfloat/multilingual-e5-small")
        emb = m.encode(["query: " + t for t in texts], normalize_embeddings=True)
        idx = {t: i for i, t in enumerate(texts)}
        cos = [float(np.dot(emb[idx[a]], emb[idx[b]])) for a, b, _, _ in pairs]
        best = max((prf(gold, [c >= th for c in cos])["f1"], th) for th in np.arange(0.70, 0.99, 0.01))
        out["e5"] = prf(gold, [c >= best[1] for c in cos])
        out["e5_note"] = f"multilingual-E5-small cosine, threshold {best[1]:.2f} chosen on these pairs (optimistic)."
    except Exception as e:
        out["e5_error"] = type(e).__name__
    return out


def selective_eval(labels_path):
    if classify.load() is None or not Path(labels_path).exists():
        return []
    df = pd.read_csv(labels_path)
    df = df[df["status"].astype(str).str.lower() == "final"].dropna(subset=["text", "department", "urgency"])
    if len(df) < 30:
        return []
    df["norm"] = df["text"].astype(str).map(nlp.normalize_text)
    _, val, _ = trainmod.split(df)
    pipe = classify.load()["department"]
    proba = pipe.predict_proba(val["norm"])
    conf = proba.max(axis=1)
    pred = pipe.classes_[proba.argmax(axis=1)]
    correct = pred == val["department"].values
    points = []
    for th in [0.0, 0.2, 0.3, 0.4, 0.5, 0.6, 0.7, 0.8, 0.9]:
        keep = conf >= th
        cov = float(keep.mean())
        acc = float(correct[keep].mean()) if keep.any() else None
        points.append({"threshold": th, "coverage": round(cov, 4), "accuracy": None if acc is None else round(acc, 4)})
    return points


def read(name):
    p = MODELS / name
    return json.loads(p.read_text()) if p.exists() else {}


def main_eval():
    ap = argparse.ArgumentParser()
    ap.add_argument("--labels", default=str(ROOT / "data" / "labels.csv"))
    args = ap.parse_args()

    lid = read("metrics_lid.json")
    cls = read("metrics_classical.json")
    trf = read("metrics_transformer.json")
    norm = normalization_eval()
    stress = stress_eval()
    dups = duplicates_eval()
    sel = selective_eval(args.labels)

    def f1(d, key):
        v = d.get(key, {})
        return v.get("macro_f1") if isinstance(v, dict) else None

    tasks = [
        {"task": "Language ID", "metric": "macro-F1, unseen spellings",
         "classical_name": "char n-gram LR", "classical": lid.get("char_lr_macro_f1"),
         "baseline_name": "rule lexicon", "baseline": lid.get("rule_macro_f1"),
         "transformer_name": "mBERT token head", "transformer": None,
         "n": lid.get("n_eval"), "note": "Transformer not run: needs token-labelled data."},
        {"task": "Normalization", "metric": "dictionary exact match",
         "classical_name": "dictionary + rules", "classical": norm["dictionary_exact"],
         "baseline_name": "protected tokens kept", "baseline": norm["protected_kept"],
         "transformer_name": "IndicXlit", "transformer": None,
         "n": norm["n"], "note": "Transformer not run: IndicXlit not integrated."},
        {"task": "Extraction (location)", "metric": "accuracy on stress set",
         "classical_name": "gazetteer", "classical": stress["location_accuracy"],
         "baseline_name": None, "baseline": None,
         "transformer_name": "mBERT BIO tagger", "transformer": None,
         "n": stress["location_n"], "note": "Transformer not run: needs span-labelled data."},
        {"task": "Department", "metric": "macro-F1, validation",
         "classical_name": "TF-IDF + LR", "classical": f1(cls, "department_val"),
         "baseline_name": None, "baseline": None,
         "transformer_name": "mBERT", "transformer": f1(trf, "department_val"),
         "n": cls.get("department_val", {}).get("n"), "note": "Same split and seed for both models."},
        {"task": "Urgency", "metric": "macro-F1, validation",
         "classical_name": "TF-IDF + LR", "classical": f1(cls, "urgency_val"),
         "baseline_name": None, "baseline": None,
         "transformer_name": "mBERT", "transformer": f1(trf, "urgency_val"),
         "n": cls.get("urgency_val", {}).get("n"), "note": f"Critical recall on stress set: {stress['critical_recall']}."},
        {"task": "Duplicates", "metric": "pair F1",
         "classical_name": "gated hybrid", "classical": dups["hybrid"]["f1"],
         "baseline_name": "TF-IDF cosine only", "baseline": dups["tfidf"]["f1"],
         "transformer_name": "multilingual-E5", "transformer": dups["e5"]["f1"] if dups["e5"] else None,
         "n": dups["n_pairs"], "note": f"False merges: hybrid {dups['hybrid']['false_merges']}, "
                                      f"TF-IDF only {dups['tfidf']['false_merges']}. {dups['e5_note']}"},
    ]
    report = {
        "data_note": "Department/urgency trained on the labels file given; LID, normalization, stress and duplicate "
                     "sets are hand-written synthetic examples. Scores show the pipeline works, not real-world accuracy.",
        "tasks": tasks,
        "selective": sel,
        "failures": stress["failures"],
        "stress_total": stress["checks"],
        "stress_passed": stress["passed"],
        "critical_recall": stress["critical_recall"],
        "false_critical": stress["false_critical"],
        "duplicates": dups,
    }
    MODELS.mkdir(exist_ok=True)
    (MODELS / "eval_report.json").write_text(json.dumps(report, indent=2, ensure_ascii=False))
    print(f"Stress test: {stress['passed']}/{stress['checks']} checks passed, {len(stress['failures'])} failures")
    for t in tasks:
        print(f"  {t['task']:<22} classical={t['classical']}  baseline={t['baseline']}  transformer={t['transformer']}")
    print("Saved models/eval_report.json")


if __name__ == "__main__":
    main_eval()
