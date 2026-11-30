"""Wire kannada.romanize into nlp.py/predict.py and make tracking-code lookup forgiving. Safe to run twice."""
import sys
from pathlib import Path


def edit(name, marker, pairs):
    p = Path(name)
    s = p.read_text(encoding="utf-8")
    if marker in s:
        print(f"{name}: already done"); return
    for old, new in pairs:
        if old not in s:
            sys.exit(f"{name}: could not find:\n{old}\nNothing changed in {name}.")
        s = s.replace(old, new, 1)
    p.write_text(s, encoding="utf-8"); print(f"{name}: patched")


edit("nlp.py", "import kannada", [
    ("import unicodedata\n", "import unicodedata\n\nimport kannada\n"),
    ("    text = redact(raw_text.strip())\n    locs = find_locations(text)",
     "    original = redact(raw_text.strip())\n    text = kannada.romanize(original)  # Kannada script -> romanized\n    locs = find_locations(text)"),
    ('        "redacted_text": text,\n        "normalized_text": normalize(tokens),\n        "native_script": to_kannada(tokens),',
     '        "redacted_text": original,\n        "romanized_text": text,\n'
     '        "input_script": "kannada" if kannada.has_kannada(original) else "latin",\n'
     '        "normalized_text": normalize(tokens),\n'
     '        "native_script": original if kannada.has_kannada(original) else to_kannada(tokens),'),
    ("    text = redact(text)\n    return normalize(tokenize(text, find_locations(text)))",
     "    text = kannada.romanize(redact(text))\n    return normalize(tokenize(text, find_locations(text)))"),
])
edit("predict.py", 'a["romanized_text"]', [
    ('nlp.find_entities(a["redacted_text"], nlp.find_locations(a["redacted_text"]))',
     'nlp.find_entities(a["romanized_text"], nlp.find_locations(a["romanized_text"]))'),
    ('if any(w in text.lower() for w in ELECTRIC_WORDS):',
     'if any(w in (text + " " + a["romanized_text"]).lower() for w in ELECTRIC_WORDS):'),
])
edit("main.py", "def clean_ref", [
    ('@app.get("/complaints/{cid}")\ndef get_complaint(cid: str):\n',
     'def clean_ref(cid: str) -> str:\n    import re\n'
     '    s = re.sub(r"[^A-Za-z0-9]", "", cid or "").upper()\n'
     '    return "CP-" + (s[2:] if s.startswith("CP") else s)\n\n\n'
     '@app.get("/complaints/{cid}")\ndef get_complaint(cid: str):\n    cid = clean_ref(cid)\n'),
])
edit("extras.py", "main.clean_ref", [
    ("def timeline(cid: str):\n    with conn() as c:\n",
     "def timeline(cid: str):\n    import main\n    cid = main.clean_ref(cid)\n    with conn() as c:\n"),
])
