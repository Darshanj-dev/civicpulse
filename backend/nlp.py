"""CivicPulse classical NLP pipeline (rule + lexicon baselines).

Everything here is a transparent, explainable baseline. Trained models live in
classify.py. Gazetteer coordinates are approximate landmark centroids.
"""
import re
import unicodedata

import kannada

try:
    from indic_transliteration import sanscript
    from indic_transliteration.sanscript import transliterate
except ImportError:  # transliteration is optional
    sanscript = None

# ---------------------------------------------------------------- redaction
EMAIL = re.compile(r"[\w.+-]+@[\w-]+\.[\w.-]+")
PHONE = re.compile(r"(?<!\d)(?:\+?91[\s-]?)?[6-9]\d{4}[\s-]?\d{5}(?!\d)")
HANDLE = re.compile(r"(?<![\w@])@[A-Za-z0-9_]{2,}")


def redact(text: str) -> str:
    text = EMAIL.sub("[EMAIL]", text)
    text = PHONE.sub("[PHONE]", text)
    text = HANDLE.sub("[HANDLE]", text)
    return text


# ---------------------------------------------------------------- gazetteer
# canonical name -> (aliases, lat, lon). Approximate centroids, NOT exact sites.
GAZETTEER = {
    "Silk Board": (["silk board junction", "silk board", "silkboard"], 12.9177, 77.6238),
    "Majestic": (["majestic", "kempegowda bus station"], 12.9767, 77.5713),
    "Hebbal": (["hebbal flyover", "hebbal"], 13.0358, 77.5970),
    "KR Puram": (["kr puram", "k r puram", "krishnarajapuram"], 13.0076, 77.6955),
    "Marathahalli": (["marathahalli", "marathalli"], 12.9569, 77.7011),
    "Koramangala": (["koramangala"], 12.9352, 77.6245),
    "Indiranagar": (["indiranagar", "indira nagar"], 12.9719, 77.6412),
    "Jayanagar": (["jayanagar"], 12.9250, 77.5938),
    "Whitefield": (["whitefield"], 12.9698, 77.7500),
    "Electronic City": (["electronic city", "e city"], 12.8452, 77.6602),
    "BTM Layout": (["btm layout", "btm"], 12.9166, 77.6101),
    "HSR Layout": (["hsr layout", "hsr"], 12.9121, 77.6446),
    "Yeshwanthpur": (["yeshwanthpur", "yeshwantpur"], 13.0285, 77.5409),
    "Banashankari": (["banashankari"], 12.9255, 77.5468),
    "MG Road": (["mg road", "m g road"], 12.9756, 77.6066),
    "Malleshwaram": (["malleshwaram", "malleswaram"], 13.0031, 77.5643),
    "Hosur Road": (["hosur road"], 12.8890, 77.6400),
}


def find_locations(text: str):
    """Exact alias match, longest alias first. Returns non-overlapping spans."""
    low = text.lower()
    candidates = []
    for name, (aliases, lat, lon) in GAZETTEER.items():
        for alias in aliases:
            for m in re.finditer(r"(?<![a-z])" + re.escape(alias) + r"(?![a-z])", low):
                candidates.append((m.start(), m.end(), name, lat, lon))
    candidates.sort(key=lambda c: (-(c[1] - c[0]), c[0]))
    taken, spans = [], []
    for s, e, name, lat, lon in candidates:
        if any(s < te and e > ts for ts, te in taken):
            continue
        taken.append((s, e))
        spans.append({"start": s, "end": e, "surface": text[s:e], "name": name, "lat": lat, "lon": lon})
    return sorted(spans, key=lambda x: x["start"])


# ---------------------------------------------------------------- tokens + language ID
TOKEN_RE = re.compile(r"\[[A-Z]+\]|[\u0C80-\u0CFF]+|[A-Za-z]+|\d+|[^\s]")
KANNADA_SCRIPT = re.compile(r"^[\u0C80-\u0CFF]+$")

KN_WORDS = {
    "illa", "ide", "ideya", "aaytu", "aytu", "aagide", "agide", "hatra", "hathra", "atra",
    "alli", "nalli", "beku", "bekagide", "thumba", "tumba", "maadi", "madi", "maadri", "sari",
    "neeru", "neer", "kasa", "raste", "rasta", "dari", "hogide", "barta", "barthilla",
    "bartilla", "ella", "yenu", "enu", "nodi", "dina", "dinagalinda", "guru", "swalpa",
    "jaasti", "gundi", "beedi", "deepa", "benki", "hogi", "bandilla", "aagilla", "maadilla",
    "yaaru", "yaake", "yake", "innu", "ivattu", "ninne", "nale", "mane", "munde", "hinde",
    "kelsa", "saar", "sir", "anna", "akka", "bidi", "kodi", "baralla", "nilthide", "bidthilla",
}
KN_SUFFIXES = ("nalli", "alli", "inda", "ige", "ge")
EN_STEMS = {
    "road", "drain", "water", "street", "light", "park", "school", "bus", "stop", "office",
    "signal", "footpath", "junction", "layout", "area", "cross", "main", "house", "lane",
    "market", "station", "hospital", "temple", "apartment", "gate", "bridge", "flyover",
}


def lang_tag(tok: str, in_location: bool) -> str:
    if in_location:
        return "LOCATION"
    if KANNADA_SCRIPT.match(tok):
        return "KN"
    if not tok.isascii() or not tok.isalpha():
        return "OTHER"
    w = tok.lower()
    if w in KN_WORDS:
        return "KN"
    for suf in KN_SUFFIXES:
        if w.endswith(suf) and w[: -len(suf)] in EN_STEMS:
            return "MIXED"
    try:  # trained char n-gram model catches unseen Kannada spellings (lid.py)
        import lid
        pred = lid.predict(w)
        if pred and pred[0] == "KN" and pred[1] >= 0.6:
            return "KN"
    except Exception:
        pass
    return "EN"


def tokenize(text: str, loc_spans):
    tokens = []
    for m in TOKEN_RE.finditer(text):
        s, e = m.start(), m.end()
        in_loc = any(s >= l["start"] and e <= l["end"] for l in loc_spans)
        tokens.append({"start": s, "end": e, "surface": m.group(0), "label": lang_tag(m.group(0), in_loc)})
    return tokens


# ---------------------------------------------------------------- normalization
SPELLING = {
    "hathra": "hatra", "atra": "hatra", "aytu": "aaytu", "agide": "aagide", "madi": "maadi",
    "rd": "road", "jn": "junction", "jnc": "junction", "pls": "please", "plz": "please",
    "strtlight": "streetlight", "garbge": "garbage", "potholes": "pothole", "tumba": "thumba",
}
PROTECTED = {"illa", "no", "not", "never", "nahi", "ಇಲ್ಲ", "aagilla", "maadilla", "bartilla", "barthilla"}


def normalize(tokens) -> str:
    out = []
    for t in tokens:
        s = t["surface"]
        w = s.lower()
        if t["label"] in ("LOCATION", "OTHER") or w in PROTECTED or not s.isascii():
            out.append(s)
            continue
        w = re.sub(r"(.)\1{2,}", r"\1\1", w)  # "sooooo" -> "soo" (conservative)
        out.append(SPELLING.get(w, w))
    return unicodedata.normalize("NFC", " ".join(out))


def normalize_text(text: str) -> str:
    """Convenience for training: same normalization used at prediction time."""
    text = kannada.romanize(redact(text))
    return normalize(tokenize(text, find_locations(text)))


def to_kannada(tokens):
    """Classical baseline: ITRANS-style rule transliteration of KN tokens only."""
    if sanscript is None:
        return None
    parts = []
    for t in tokens:
        s = t["surface"]
        if t["label"] == "KN" and s.isascii():  # MIXED keeps its English root
            parts.append(transliterate(s.lower(), sanscript.ITRANS, sanscript.KANNADA))
        else:
            parts.append(s)
    return " ".join(parts)


# ---------------------------------------------------------------- entities
def _rx(p):
    return re.compile(r"(?<![a-z])(?:" + p + r")(?![a-z])", re.I)


ISSUES = [
    (_rx(r"pot ?holes?|gundi|road damage|broken road|road broken|footpath broken|broken footpath"), "road damage", "ROADS"),
    (_rx(r"garbage|kasa|waste|trash|dumping|dumped"), "garbage", "WASTE"),
    (_rx(r"no water|water supply|neeru|neer|water leak|pipe burst|pipe leak|leaking pipe"), "water supply", "WATER"),
    (_rx(r"drains?|blocked drain|flood(?:ing|ed)?|sewage|manhole|water ?logging"), "drainage", "DRAINAGE"),
    (_rx(r"street ?lights?|lamp post|light not working"), "streetlight", "STREETLIGHT"),
    (_rx(r"live wire|wires?|current|transformer|electric(?:ity)?|power cut|sparking"), "electrical", "ELECTRICITY"),
    (_rx(r"mosquito(?:es)?|stagnant|dead (?:dog|animal|cat)|stink(?:ing)?|bad smell"), "public health", "PUBLIC_HEALTH"),
]
DURATION = _rx(r"(?:\d+|one|two|three|four|five|six|seven|ten)\s*(?:days?|weeks?|months?|hours?|hrs?|dina|dinagalinda|vaara)")


def find_entities(text: str, loc_spans):
    ents = [{"start": l["start"], "end": l["end"], "surface": l["surface"], "label": "LOCATION"} for l in loc_spans]
    issues = []
    for rx, issue, dept in ISSUES:
        for m in rx.finditer(text):
            ents.append({"start": m.start(), "end": m.end(), "surface": m.group(0), "label": "ISSUE"})
            issues.append((m.start(), issue, dept))
    for m in DURATION.finditer(text):
        ents.append({"start": m.start(), "end": m.end(), "surface": m.group(0), "label": "DURATION"})
    ents.sort(key=lambda e: e["start"])
    issues.sort()
    return ents, [(i, d) for _, i, d in issues]


# ---------------------------------------------------------------- safety policy
HAZARD = re.compile(
    r"(?<![a-z])(live wires?|wires? (?:hanging|fallen|fell|cut|exposed|lying|on (?:the )?road)|"
    r"hanging wires?|exposed wires?|current wires?|electric shock|sparking|"
    r"transformer (?:blast|burst|fire)|fire|benki|smoke|gas leak|ತಂತಿ|ಬೆಂಕಿ)(?![a-z])",
    re.I,
)
STILL_ACTIVE = re.compile(
    r"(?:not|never|nobody|no one|innu|yet to be|still not)\s+(?:\w+\s+)?(?:fixed|repaired|removed|cleared)|"
    r"(?:fixed|repaired|removed|cleared)\s+(?:maadilla|illa|not)",
    re.I,
)
RESOLVED = re.compile(r"(?<![a-z])(?:fixed|repaired|resolved|removed|cleared|sari maadid\w*|sari aagide|ಸರಿ)(?![a-z])", re.I)
NEG_BEFORE = re.compile(r"(?<![a-z])(?:no|not|without)\W+(?:\w+\W+){0,2}$", re.I)
NEG_AFTER = re.compile(r"^\W*(?:illa|ಇಲ್ಲ|not there|is not|isn't)", re.I)

SAFETY_ADVICE = ("If anyone is in immediate danger, call 112 (emergency) or 1912 (BESCOM). "
                 "This prototype does not dispatch anyone.")


def safety_check(text: str):
    """Negation/resolution-aware hazard flag. When unsure, it flags (review > silence)."""
    active, cleared = [], []
    for clause in re.split(r"[.;!?\n]|\bbut\b", text, flags=re.I):
        for m in HAZARD.finditer(clause):
            word = m.group(0)
            if STILL_ACTIVE.search(clause):
                active.append(word)
            elif RESOLVED.search(clause) or NEG_BEFORE.search(clause[: m.start()]) or NEG_AFTER.search(clause[m.end():]):
                cleared.append(word)
            else:
                active.append(word)
    if active:
        return {"hazard": True, "reason": f"active hazard words: {', '.join(dict.fromkeys(active))}", "advice": SAFETY_ADVICE}
    if cleared:
        return {"hazard": False, "reason": f"hazard mentioned but negated/resolved: {', '.join(dict.fromkeys(cleared))}", "advice": None}
    return {"hazard": False, "reason": None, "advice": None}


# ---------------------------------------------------------------- full pipeline
def _primary_issue(issues, safety):
    """Primary route = highest credible risk: an active hazard outranks other issues."""
    if not issues:
        return None
    if safety["hazard"]:
        for issue, dept in issues:
            if dept == "ELECTRICITY":
                return issue
    return issues[0][0]


def analyze(raw_text: str) -> dict:
    original = redact(raw_text.strip())
    text = kannada.romanize(original)  # Kannada script -> romanized
    locs = find_locations(text)
    tokens = tokenize(text, locs)
    entities, issues = find_entities(text, locs)
    safety = safety_check(text)
    for m in HAZARD.finditer(text):
        if safety["hazard"]:
            entities.append({"start": m.start(), "end": m.end(), "surface": m.group(0), "label": "HAZARD"})
    entities.sort(key=lambda e: e["start"])

    reasons = []
    if locs:
        first = locs[0]
        location = {"name": first["name"], "lat": first["lat"], "lon": first["lon"], "precision": "approximate"}
        if len({l["name"] for l in locs}) > 1:
            reasons.append("multiple locations mentioned")
    else:
        location = {"name": None, "lat": None, "lon": None, "precision": "unknown"}
        reasons.append("location unknown")

    return {
        "redacted_text": original,
        "romanized_text": text,
        "input_script": "kannada" if kannada.has_kannada(original) else "latin",
        "normalized_text": normalize(tokens),
        "native_script": original if kannada.has_kannada(original) else to_kannada(tokens),
        "tokens": tokens,
        "entities": entities,
        "location": location,
        "safety": safety,
        "review_reasons": reasons,
        "_issue": _primary_issue(issues, safety),
    }
