"""Add the citizen reply draft to the API (stretch goal). Safe to run twice."""
import sys
from pathlib import Path

p = Path("main.py")
s = p.read_text(encoding="utf-8")
if "import reply" in s:
    print("main.py: reply already added")
    sys.exit()
for old, new in [
    ("import classify\nimport nlp\n", "import classify\nimport nlp\nimport reply\n"),
    ('    r["id"] = None\n    return r\n', '    r["id"] = None\n    r["reply"] = reply.draft(r)\n    return r\n'),
    ('        r["id"] = "CP-" + uuid.uuid4().hex[:8].upper()\n',
     '        r["id"] = "CP-" + uuid.uuid4().hex[:8].upper()\n        r["reply"] = reply.draft(r, ref=r["id"])\n'),
]:
    if old not in s:
        sys.exit(f"main.py: could not find:\n{old}\nNothing changed.")
    s = s.replace(old, new, 1)
p.write_text(s, encoding="utf-8")
print("main.py: reply added")
