"""Wire kannada.romanize into nlp.py and predict.py. Safe to run twice."""
from pathlib import Path

nlp = Path("nlp.py")
s = nlp.read_text(encoding="utf-8")
if "import kannada" not in s:
    s = s.replace("import unicodedata\n", "import unicodedata\n\nimport kannada\n", 1)
    old = "    text = redact(raw_text.strip())\n    locs = find_locations(text)"
    assert old in s, "analyze() start not found"
    s = s.replace(old, "    original = redact(raw_text.strip())\n    text = kannada.romanize(original)  # Kannada script -> romanized\n    locs = find_locations(text)", 1)
    old = '        "redacted_text": text,\n        "normalized_text": normalize(tokens),\n        "native_script": to_kannada(tokens),'
    assert old in s, "analyze() return not found"
    s = s.replace(old, '        "redacted_text": original,\n        "romanized_text": text,\n'
                       '        "input_script": "kannada" if kannada.has_kannada(original) else "latin",\n'
                       '        "normalized_text": normalize(tokens),\n'
                       '        "native_script": original if kannada.has_kannada(original) else to_kannada(tokens),', 1)
    old = '    text = redact(text)\n    return normalize(tokenize(text, find_locations(text)))'
    assert old in s, "normalize_text not found"
    s = s.replace(old, '    text = kannada.romanize(redact(text))\n    return normalize(tokenize(text, find_locations(text)))', 1)
    nlp.write_text(s, encoding="utf-8")
    print("nlp.py patched")
else:
    print("nlp.py already patched")

p = Path("predict.py")
s = p.read_text(encoding="utf-8")
old = 'nlp.find_entities(a["redacted_text"], nlp.find_locations(a["redacted_text"]))'
if old in s:
    s = s.replace(old, 'nlp.find_entities(a["romanized_text"], nlp.find_locations(a["romanized_text"]))')
    s = s.replace('if any(w in text.lower() for w in ELECTRIC_WORDS):',
                  'if any(w in (text + " " + a["romanized_text"]).lower() for w in ELECTRIC_WORDS):')
    p.write_text(s, encoding="utf-8")
    print("predict.py patched")
else:
    print("predict.py already patched")

# ---- forgiving tracking IDs: "cp 1a2b3c4d", "1A2B3C4D", "CP-1A2B-3C4D" all find CP-1A2B3C4D
m = Path("main.py")
s = m.read_text(encoding="utf-8")
if "def clean_ref" not in s:
    old = '@app.get("/complaints/{cid}")\ndef get_complaint(cid: str):\n'
    assert old in s, "get_complaint not found"
    s = s.replace(old, 'def clean_ref(cid: str) -> str:\n'
                       '    import re\n'
                       '    s = re.sub(r"[^A-Za-z0-9]", "", cid or "").upper()\n'
                       '    return "CP-" + (s[2:] if s.startswith("CP") else s)\n\n\n'
                       + old + '    cid = clean_ref(cid)\n', 1)
    m.write_text(s, encoding="utf-8")
    print("main.py patched")
else:
    print("main.py already patched")

e = Path("extras.py")
s = e.read_text(encoding="utf-8")
old = 'def timeline(cid: str):\n    with conn() as c:\n'
if old in s:
    s = s.replace(old, 'def timeline(cid: str):\n    import main\n    cid = main.clean_ref(cid)\n    with conn() as c:\n', 1)
    e.write_text(s, encoding="utf-8")
    print("extras.py patched")
else:
    print("extras.py already patched")
