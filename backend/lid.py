"""Trained token language ID: character 2-5 gram TF-IDF + logistic regression (KN vs EN, romanized).

Training words are a seed lexicon (synthetic, written by the team). The evaluation measures
generalisation to UNSEEN spelling variants (hathra/atra, aaytu/aitu), which a lookup-only rule
tagger cannot handle. Disclose this as a synthetic evaluation.

Usage:  python lid.py        # trains models/lid.joblib and writes models/metrics_lid.json
"""
import json
import random
from pathlib import Path

import joblib
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import f1_score
from sklearn.pipeline import Pipeline

MODEL_PATH = Path(__file__).parent / "models" / "lid.joblib"
METRICS_PATH = Path(__file__).parent / "models" / "metrics_lid.json"
SEED = 42

KN_EXTRA = [
    "bega", "banni", "hogbeku", "maadbeku", "agtilla", "kodtilla", "barolla", "nodkoli", "heli", "kelsa",
    "naavu", "neevu", "avaru", "illi", "alli", "elli", "yavaga", "eega", "aamele", "modlu", "sumne", "thumba",
    "chennagilla", "ketthogide", "muridide", "biddide", "tumbide", "nintide", "harididhe", "bandide", "hogide",
    "maadidru", "maadilla", "sariyagilla", "dodda", "chikka", "rasthe", "beedhi", "manege", "ooru", "neeru",
    "kasa", "vidyut", "deepa", "olle", "ketta", "jana", "makkalu", "hudugaru", "ajji", "thatha", "saku",
    "beku", "beda", "gottilla", "gottu", "baralilla", "kaaytidivi", "dinagalu", "vaara", "tingalu", "ninne",
    "naale", "ivattu", "munde", "hinde", "pakka", "ondu", "eradu", "mooru", "naalku", "aidu", "swalpa",
    "jaasti", "kammi", "yenadru", "yaaradru", "hege", "yaake", "aaytu", "aagide", "ide", "illa",
]
EN_WORDS = [
    "road", "water", "supply", "pothole", "garbage", "drain", "street", "light", "wire", "live", "hanging",
    "near", "since", "days", "week", "month", "huge", "big", "small", "broken", "damage", "please", "help",
    "fix", "check", "problem", "issue", "complaint", "station", "bus", "stop", "junction", "layout", "cross",
    "main", "school", "hospital", "market", "temple", "park", "house", "lane", "flooding", "sewage", "manhole",
    "leak", "pipe", "burst", "pressure", "dirty", "smell", "mosquito", "stagnant", "dead", "dog", "animal",
    "tree", "branch", "fallen", "noise", "construction", "power", "cut", "transformer", "sparking", "pole",
    "electric", "current", "danger", "accident", "kids", "people", "every", "night", "morning", "today",
    "yesterday", "still", "not", "working", "collected", "vehicle", "truck", "dumping", "waste", "trash",
    "footpath", "crack", "blocked", "overflow", "after", "rain", "very", "bad", "condition", "nobody",
    "cares", "officials", "again", "urgent", "immediately", "repair", "repaired", "fixed", "cleared",
    "exposed", "open", "dark", "unsafe", "children", "elderly", "traffic", "jam", "signal", "flyover",
    "bridge", "apartment", "gate", "office", "area", "colony", "block", "sector", "phase", "stage",
]


def variants(word: str) -> set:
    """Common romanisation variants of a Kannada word (spelling drift)."""
    out = set()
    swaps = [("th", "t"), ("t", "th"), ("aa", "a"), ("ee", "i"), ("oo", "u"), ("dh", "d"), ("d", "dh"),
             ("ai", "ay"), ("ay", "ai"), ("u", "oo"), ("i", "ee")]
    for a, b in swaps:
        if a in word:
            out.add(word.replace(a, b, 1))
    if len(word) > 3:
        out.add(word + word[-1])
    if word.startswith("h") and len(word) > 3:
        out.add(word[1:])
    return {v for v in out if v != word and v.isalpha()}


def featurizer() -> Pipeline:
    return Pipeline([
        ("chars", TfidfVectorizer(analyzer="char_wb", ngram_range=(2, 5), sublinear_tf=True)),
        ("clf", LogisticRegression(max_iter=2000, class_weight="balanced")),
    ])


_model = None


def load():
    global _model
    if _model is None and MODEL_PATH.exists():
        _model = joblib.load(MODEL_PATH)
    return _model


def predict(word: str):
    """Return (label, probability) or None if the model is not trained."""
    m = load()
    if m is None:
        return None
    p = m.predict_proba([word.lower()])[0]
    i = int(p.argmax())
    return str(m.classes_[i]), float(p[i])


def train():
    import nlp

    rng = random.Random(SEED)
    kn = sorted(set(nlp.KN_WORDS) | set(KN_EXTRA))
    en = sorted(set(EN_WORDS))
    known = set(kn) | set(en)
    kn_eval = sorted({v for w in kn for v in variants(w)} - known)
    rng.shuffle(en)
    cut = int(len(en) * 0.8)
    en_train, en_eval = en[:cut], en[cut:]

    X = kn + en_train
    y = ["KN"] * len(kn) + ["EN"] * len(en_train)
    model = featurizer().fit(X, y)
    MODEL_PATH.parent.mkdir(exist_ok=True)
    joblib.dump(model, MODEL_PATH)

    Xe = kn_eval + en_eval
    ye = ["KN"] * len(kn_eval) + ["EN"] * len(en_eval)
    rule = ["KN" if w in nlp.KN_WORDS else "EN" for w in Xe]
    learned = list(model.predict(Xe))
    metrics = {
        "eval": "unseen romanisation variants (synthetic)",
        "n_train": len(X), "n_eval": len(Xe),
        "rule_macro_f1": round(f1_score(ye, rule, average="macro"), 4),
        "char_lr_macro_f1": round(f1_score(ye, learned, average="macro"), 4),
        "examples": [{"word": w, "gold": g, "rule": r, "char_lr": l}
                     for w, g, r, l in list(zip(Xe, ye, rule, learned))[:12]],
    }
    METRICS_PATH.write_text(json.dumps(metrics, indent=2, ensure_ascii=False))
    print(f"LID: rule F1 {metrics['rule_macro_f1']} vs char n-gram LR F1 {metrics['char_lr_macro_f1']} "
          f"on {len(Xe)} unseen words")
    return metrics


if __name__ == "__main__":
    train()
