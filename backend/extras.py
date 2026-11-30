"""Officer workflow: corrections, status, incidents (merge/split/undo), audit trail, analytics, map, metrics."""
import json
import uuid
from datetime import datetime, timezone
from pathlib import Path
from typing import List, Optional

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field

router = APIRouter()

DEPARTMENTS = {"ROADS", "WASTE", "WATER", "DRAINAGE", "STREETLIGHT", "ELECTRICITY", "PUBLIC_HEALTH", "OTHER_REVIEW"}
URGENCIES = {"LOW", "MEDIUM", "HIGH", "CRITICAL", "UNKNOWN"}
STATUSES = {"new", "assigned", "in_progress", "resolved", "reopened"}
MODELS_DIR = Path(__file__).parent / "models"


def conn():
    import main  # lazy: main is fully loaded by request time
    c = main.db()
    c.executescript("""
        CREATE TABLE IF NOT EXISTS incidents (id TEXT PRIMARY KEY, created_at TEXT NOT NULL);
        CREATE TABLE IF NOT EXISTS incident_members (
            complaint_id TEXT PRIMARY KEY REFERENCES complaints(id),
            incident_id TEXT NOT NULL REFERENCES incidents(id),
            joined_at TEXT NOT NULL);
        CREATE TABLE IF NOT EXISTS review_events (
            id INTEGER PRIMARY KEY AUTOINCREMENT, complaint_id TEXT, incident_id TEXT,
            actor TEXT NOT NULL, action TEXT NOT NULL, before_json TEXT, after_json TEXT,
            reason TEXT NOT NULL, ts TEXT NOT NULL);
    """)
    return c


def now():
    return datetime.now(timezone.utc).isoformat()


def log(c, actor, action, reason, complaint_id=None, incident_id=None, before=None, after=None):
    c.execute(
        "INSERT INTO review_events (complaint_id, incident_id, actor, action, before_json, after_json, reason, ts)"
        " VALUES (?,?,?,?,?,?,?,?)",
        (complaint_id, incident_id, actor, action,
         json.dumps(before) if before is not None else None,
         json.dumps(after) if after is not None else None, reason, now()),
    )


def complaint_rows(c, where="", params=()):
    rows = c.execute(
        "SELECT c.*, m.incident_id FROM complaints c LEFT JOIN incident_members m ON m.complaint_id = c.id "
        + where + " ORDER BY c.created_at DESC LIMIT 300", params).fetchall()
    return [dict(r) for r in rows]


def incident_dict(c, iid):
    row = c.execute("SELECT * FROM incidents WHERE id = ?", (iid,)).fetchone()
    if row is None:
        return None
    return {**dict(row), "members": complaint_rows(c, "WHERE m.incident_id = ?", (iid,))}


class ReviewIn(BaseModel):
    actor: str = Field(min_length=1, max_length=60)
    reason: str = Field(min_length=3, max_length=300)
    department: Optional[str] = None
    urgency: Optional[str] = None
    status: Optional[str] = None


class MergeIn(BaseModel):
    complaint_ids: List[str] = Field(min_length=2, max_length=50)
    actor: str = Field(min_length=1, max_length=60)
    reason: str = Field(min_length=3, max_length=300)


class SplitIn(BaseModel):
    complaint_id: str
    actor: str = Field(min_length=1, max_length=60)
    reason: str = Field(min_length=3, max_length=300)


@router.get("/dashboard/complaints")
def dashboard_complaints():
    with conn() as c:
        return complaint_rows(c)


@router.patch("/complaints/{cid}/review")
def review(cid: str, body: ReviewIn):
    """Officer correction / status change. Every change is logged with actor, time and reason."""
    if body.department and body.department not in DEPARTMENTS:
        raise HTTPException(422, f"department must be one of {sorted(DEPARTMENTS)}")
    if body.urgency and body.urgency not in URGENCIES:
        raise HTTPException(422, f"urgency must be one of {sorted(URGENCIES)}")
    if body.status and body.status not in STATUSES:
        raise HTTPException(422, f"status must be one of {sorted(STATUSES)}")
    changes = {k: v for k, v in {"department": body.department, "urgency": body.urgency, "status": body.status}.items() if v}
    if not changes:
        raise HTTPException(422, "nothing to change")
    with conn() as c:
        row = c.execute("SELECT * FROM complaints WHERE id = ?", (cid,)).fetchone()
        if row is None:
            raise HTTPException(404, "complaint not found")
        before = {k: row[k] for k in changes}
        c.execute("UPDATE complaints SET " + ", ".join(f"{k} = ?" for k in changes) + " WHERE id = ?",
                  (*changes.values(), cid))
        log(c, body.actor, "review", body.reason, complaint_id=cid, before=before, after=changes)
        return complaint_rows(c, "WHERE c.id = ?", (cid,))[0]


@router.post("/incidents/merge")
def merge(body: MergeIn):
    """Officer-confirmed merge of complaints into one incident. Original complaint IDs are kept."""
    ids = list(dict.fromkeys(body.complaint_ids))
    if len(ids) < 2:
        raise HTTPException(422, "need at least two different complaints")
    with conn() as c:
        found = {r["id"] for r in c.execute(
            f"SELECT id FROM complaints WHERE id IN ({','.join('?' * len(ids))})", ids)}
        missing = [i for i in ids if i not in found]
        if missing:
            raise HTTPException(404, f"unknown complaints: {missing}")
        existing = {r["incident_id"] for r in c.execute(
            f"SELECT incident_id FROM incident_members WHERE complaint_id IN ({','.join('?' * len(ids))})", ids)}
        if len(existing) > 1:
            raise HTTPException(409, "complaints belong to different incidents; split one first")
        iid = existing.pop() if existing else "INC-" + uuid.uuid4().hex[:6].upper()
        if not c.execute("SELECT 1 FROM incidents WHERE id = ?", (iid,)).fetchone():
            c.execute("INSERT INTO incidents (id, created_at) VALUES (?, ?)", (iid, now()))
        for cid in ids:
            cur = c.execute("INSERT OR IGNORE INTO incident_members (complaint_id, incident_id, joined_at) VALUES (?,?,?)",
                            (cid, iid, now()))
            if cur.rowcount:
                log(c, body.actor, "merge", body.reason, complaint_id=cid, incident_id=iid)
        return incident_dict(c, iid)


@router.post("/incidents/{iid}/split")
def split(iid: str, body: SplitIn):
    """Remove one complaint from an incident (also used as undo). Dissolves incidents left with one report."""
    with conn() as c:
        if not c.execute("SELECT 1 FROM incident_members WHERE complaint_id = ? AND incident_id = ?",
                         (body.complaint_id, iid)).fetchone():
            raise HTTPException(404, "complaint is not in this incident")
        c.execute("DELETE FROM incident_members WHERE complaint_id = ?", (body.complaint_id,))
        log(c, body.actor, "split", body.reason, complaint_id=body.complaint_id, incident_id=iid)
        left = [r["complaint_id"] for r in c.execute(
            "SELECT complaint_id FROM incident_members WHERE incident_id = ?", (iid,))]
        dissolved = len(left) < 2
        if dissolved:
            c.execute("DELETE FROM incident_members WHERE incident_id = ?", (iid,))
            c.execute("DELETE FROM incidents WHERE id = ?", (iid,))
            log(c, body.actor, "dissolve", "fewer than two reports left", incident_id=iid)
        return {"incident_id": iid, "removed": body.complaint_id, "dissolved": dissolved}


@router.get("/incidents")
def incidents():
    with conn() as c:
        ids = [r["id"] for r in c.execute("SELECT id FROM incidents ORDER BY created_at DESC")]
        return [incident_dict(c, i) for i in ids]


@router.get("/dashboard/events")
def events(limit: int = 50):
    with conn() as c:
        rows = c.execute("SELECT * FROM review_events ORDER BY id DESC LIMIT ?", (min(limit, 300),)).fetchall()
        return [dict(r) for r in rows]


@router.get("/complaints/{cid}/timeline")
def timeline(cid: str):
    import main
    cid = main.clean_ref(cid)
    with conn() as c:
        row = c.execute("SELECT id, created_at FROM complaints WHERE id = ?", (cid,)).fetchone()
        if row is None:
            raise HTTPException(404, "complaint not found")
        ev = [dict(r) for r in c.execute("SELECT * FROM review_events WHERE complaint_id = ? ORDER BY id", (cid,))]
        return [{"action": "created", "ts": row["created_at"], "actor": "citizen", "reason": "submitted"}] + ev


@router.get("/analytics")
def analytics():
    """Counts reflect reporting activity, not true prevalence of problems."""
    with conn() as c:
        one = lambda q: c.execute(q).fetchone()[0]
        group = lambda col, default: {r[0]: r[1] for r in c.execute(
            f"SELECT COALESCE({col}, '{default}') AS k, COUNT(*) FROM complaints GROUP BY k ORDER BY COUNT(*) DESC")}
        return {
            "total": one("SELECT COUNT(*) FROM complaints"),
            "open": one("SELECT COUNT(*) FROM complaints WHERE status != 'resolved'"),
            "hazards": one("SELECT COUNT(*) FROM complaints WHERE hazard = 1 AND status != 'resolved'"),
            "unknown_location": one("SELECT COUNT(*) FROM complaints WHERE lat IS NULL"),
            "incidents": one("SELECT COUNT(*) FROM incidents"),
            "by_department": group("department", "UNPREDICTED"),
            "by_location": group("location", "Unknown"),
            "by_status": group("status", "new"),
        }


@router.get("/dashboard/metrics")
def metrics():
    """Flattened real metrics from training runs. Empty list if nothing has been trained."""
    out = []
    for f in sorted(MODELS_DIR.glob("metrics_*.json")):
        data = json.loads(f.read_text())
        model = f.stem.replace("metrics_", "")
        for key, val in data.items():
            if isinstance(val, dict) and "macro_f1" in val:
                task, _, split_name = key.rpartition("_")
                out.append({"model": model, "task": task, "split": split_name,
                            "macro_f1": val["macro_f1"], "accuracy": val.get("accuracy"), "n": val.get("n")})
    return out


@router.get("/dashboard/eval")
def eval_report():
    """Six-task comparison, selective prediction and stress-test failures written by evaluate.py."""
    p = MODELS_DIR / "eval_report.json"
    return json.loads(p.read_text()) if p.exists() else {}
