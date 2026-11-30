import sys
p = sys.argv[1]
s = open(p, encoding="utf-8").read()
old = '            return "MIXED"\n    return "EN"\n'
new = ('            return "MIXED"\n'
       '    try:  # trained char n-gram model catches unseen Kannada spellings (lid.py)\n'
       '        import lid\n'
       '        pred = lid.predict(w)\n'
       '        if pred and pred[0] == "KN" and pred[1] >= 0.6:\n'
       '            return "KN"\n'
       '    except Exception:\n'
       '        pass\n'
       '    return "EN"\n')
if "import lid" in s:
    print("nlp.py already patched")
elif s.count(old) != 1:
    sys.exit("Could not find the lang_tag ending in nlp.py - not patched")
else:
    open(p, "w", encoding="utf-8").write(s.replace(old, new))
    print("nlp.py patched")
