"""Classical department + urgency classifiers: TF-IDF (word 1-2 + char 3-5) + logistic regression."""
from pathlib import Path

import joblib
import numpy as np
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.pipeline import FeatureUnion, Pipeline

MODEL_PATH = Path(__file__).parent / "models" / "classical.joblib"
TASKS = ("department", "urgency")


def make_pipeline() -> Pipeline:
    features = FeatureUnion([
        ("word", TfidfVectorizer(analyzer="word", ngram_range=(1, 2), sublinear_tf=True)),
        ("char", TfidfVectorizer(analyzer="char_wb", ngram_range=(3, 5), sublinear_tf=True)),
    ])
    return Pipeline([
        ("features", features),
        ("clf", LogisticRegression(max_iter=2000, class_weight="balanced")),
    ])


_models = None


def load():
    """Load trained models once; returns None if not trained yet."""
    global _models
    if _models is None and MODEL_PATH.exists():
        _models = joblib.load(MODEL_PATH)
    return _models


def explain(pipe: Pipeline, text: str, label: str, k: int = 5):
    """Top words/char-grams pushing toward `label` (linear feature weights x tf-idf)."""
    feats = pipe.named_steps["features"]
    clf = pipe.named_steps["clf"]
    x = feats.transform([text])
    names = feats.get_feature_names_out()
    idx = list(clf.classes_).index(label)
    coef = clf.coef_[idx] if clf.coef_.shape[0] > 1 else (clf.coef_[0] if idx == 1 else -clf.coef_[0])
    row = x.tocoo()
    contrib = sorted(((float(v * coef[j]), names[j]) for j, v in zip(row.col, row.data)), reverse=True)
    return [{"feature": n.split("__", 1)[-1], "weight": round(w, 4)} for w, n in contrib[:k] if w > 0]


def predict(norm_text: str):
    models = load()
    if models is None:
        return None
    out = {}
    for task in TASKS:
        pipe = models[task]
        p = pipe.predict_proba([norm_text])[0]
        classes = pipe.classes_
        order = np.argsort(p)[::-1]
        label = str(classes[order[0]])
        out[task] = {
            "label": label,
            "confidence": float(p[order[0]]),
            "top": [{"label": str(classes[i]), "probability": float(p[i])} for i in order[:2]],
            "evidence": explain(pipe, norm_text, label),
        }
    return out
