"""CivicPulse API. Run:  uvicorn main:app --host 127.0.0.1 --port 8000"""
import math
import sqlite3
import uuid
from datetime import datetime, timedelta, timezone
from pathlib import Path

from fastapi import FastAPI
from fastapi.responses import JSONResponse
from pydantic import BaseModel, Field
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity

import classify
import nlp
import reply

DB_PATH = Path(__file__).parent / "civicpulse.db"
LOW_CONFIDENCE = 0.5
DUP_RADIUS_M = 150      # initial gate from the blueprint; tune on labelled pairs
DUP_WINDOW_H = 72
DUP_THRESHOLD = 0.5     # review trigger, not a calibrated probability

app = FastAPI(title="CivicPulse API")


def db():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    conn.execute("""CREATE TABLE IF NOT EXISTS complaints (
        id TEXT PRIMARY KEY, redacted_text TEXT NOT NULL, normalized_text TEXT NOT NULL,
        issue TEXT, location TEXT, lat REAL, lon REAL, department TEXT, urgency TEXT,
        hazard INTEGER NOT NULL DEFAULT 0, status TEXT NOT NULL DEFAULT 'new',
        created_at TEXT NOT NULL)""")
    return conn


class ComplaintIn(BaseModel):
    text: str = Field(min_length=1, max_length=2000)
    source_type: str = "consented"


def metres(lat1, lon1, lat2, lon2):
    r = 6371000
    p1, p2 = math.radians(lat1), math.radians(lat2)
    a = math.sin((p2 - p1) / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(math.radians(lon2 - lon1) / 2) ** 2
    return 2 * r * math.asin(math.sqrt(a))


def find_duplicates(result, conn):
    """Classical TF-IDF cosine + issue, distance and time gates. Missing location -> no candidates."""
    loc, issue = result["location"], result["_issue"]
    if loc["lat"] is None or issue is None:
        return []
    since = (datetime.now(timezone.utc) - timedelta(hours=DUP_WINDOW_H)).isoformat()
    rows = conn.execute(
        "SELECT * FROM complaints WHERE issue = ? AND lat IS NOT NULL AND created_at >= ?", (issue, since)
    ).fetchall()
    if not rows:
        return []
    texts = [r["normalized_text"] for r in rows] + [result["normalized_text"]]
    m = TfidfVectorizer(analyzer="char_wb", ngram_range=(3, 5)).fit_transform(texts)
    sims = cosine_similarity(m[len(rows)], m[: len(rows)])[0]
    out = []
    for row, sim in zip(rows, sims):
        d = metres(loc["lat"], loc["lon"], row["lat"], row["lon"])
        if d > DUP_RADIUS_M:
            continue
        score = 0.8 * max(float(sim), 0.0) + 0.2 * (1 - d / DUP_RADIUS_M)
        if score >= DUP_THRESHOLD:
            out.append({
                "complaint_id": row["id"],
                "score": round(score, 3),
                "reason": f"same issue ({issue}), ~{int(d)} m apart, text similarity {sim:.2f}",
            })
    return sorted(out, key=lambda x: -x["score"])[:5]


def build(text, conn):
    r = nlp.analyze(text)
    preds = classify.predict(r["normalized_text"])
    reasons = list(r["review_reasons"])
    if r["safety"]["hazard"]:
        reasons.insert(0, "possible active hazard")
    if preds is None:
        r["department"] = r["urgency"] = None
        r["model_status"] = "untrained"
        reasons.append("model not trained")
    else:
        r["department"], r["urgency"] = preds["department"], preds["urgency"]
        r["model_status"] = "classical"
        for task in classify.TASKS:
            if preds[task]["confidence"] < LOW_CONFIDENCE:
                reasons.append(f"low {task} confidence")
    r["duplicate_candidates"] = find_duplicates(r, conn)
    r["review_required"] = bool(reasons)
    r["review_reasons"] = reasons
    r["id"] = None
    r["reply"] = reply.draft(r)
    return r


def public(r):
    return {k: v for k, v in r.items() if not k.startswith("_")}


@app.get("/health")
def health():
    model = classify.load()
    return {"status": "ok" if model else "degraded", "model": "classical" if model else None}


@app.post("/complaints/analyze")
def analyze(body: ComplaintIn):
    """Preview only: nothing is stored. 503 if the model is untrained (safety still reported)."""
    with db() as conn:
        r = build(body.text, conn)
    if r["model_status"] == "untrained":
        return JSONResponse(status_code=503, content=public(r))
    return public(r)


@app.post("/complaints", status_code=201)
def create(body: ComplaintIn):
    with db() as conn:
        r = build(body.text, conn)
        r["id"] = "CP-" + uuid.uuid4().hex[:8].upper()
        r["reply"] = reply.draft(r, ref=r["id"])
        loc = r["location"]
        conn.execute(
            "INSERT INTO complaints (id, redacted_text, normalized_text, issue, location, lat, lon,"
            " department, urgency, hazard, created_at) VALUES (?,?,?,?,?,?,?,?,?,?,?)",
            (r["id"], r["redacted_text"], r["normalized_text"], r["_issue"], loc["name"], loc["lat"], loc["lon"],
             (r["department"] or {}).get("label"), (r["urgency"] or {}).get("label"),
             int(r["safety"]["hazard"]), datetime.now(timezone.utc).isoformat()),
        )
    return public(r)


@app.get("/complaints")
def list_complaints(limit: int = 100):
    with db() as conn:
        rows = conn.execute("SELECT * FROM complaints ORDER BY created_at DESC LIMIT ?", (min(limit, 500),)).fetchall()
    return [dict(r) for r in rows]


def clean_ref(cid: str) -> str:
    import re
    s = re.sub(r"[^A-Za-z0-9]", "", cid or "").upper()
    return "CP-" + (s[2:] if s.startswith("CP") else s)


@app.get("/complaints/{cid}")
def get_complaint(cid: str):
    cid = clean_ref(cid)
    with db() as conn:
        row = conn.execute("SELECT * FROM complaints WHERE id = ?", (cid,)).fetchone()
    if row is None:
        return JSONResponse(status_code=404, content={"detail": "not found"})
    return dict(row)

# Officer workflow endpoints (extras.py)
from extras import router as _extras_router  # noqa: E402
app.include_router(_extras_router)
