"""Kannada script -> romanized Kannada, so script complaints use the same pipeline as Kanglish ones.

The model and lexicons were built on romanized text ("Silk Board hatra gundi"). A complaint typed
in Kannada script ("ಸಿಲ್ಕ್ ಬೋರ್ಡ್ ಹತ್ರ ಗುಂಡಿ") is converted word by word:
  1. multi-word phrases (ಬೀದಿ ದೀಪ -> street light, ಸರಿ ಮಾಡಿಲ್ಲ -> not repaired)
  2. a civic word list (places, issues, hazard, negation, numbers)
  3. the same word with a case suffix removed (ಜಯನಗರದಲ್ಲಿ -> jayanagar alli)
  4. otherwise rule transliteration (ITRANS, simplified to everyday spelling)
Latin text and digits are left unchanged, so mixed-script complaints work too.
"""
import re

try:
    from indic_transliteration import sanscript
    from indic_transliteration.sanscript import transliterate
except ImportError:
    sanscript = None

KN_CHARS = re.compile("[\u0c80-\u0cff]")
KN_RUN = re.compile("[\u0c80-\u0cff\u200c\u200d]+")
KN_DIGITS = str.maketrans("೦೧೨೩೪೫೬೭೮೯", "0123456789")

PHRASES = {
    "ಸಿಲ್ಕ್ ಬೋರ್ಡ್": "silk board", "ಎಲೆಕ್ಟ್ರಾನಿಕ್ ಸಿಟಿ": "electronic city", "ಎಂ ಜಿ ರಸ್ತೆ": "mg road",
    "ಎಂಜಿ ರಸ್ತೆ": "mg road", "ಹೊಸೂರು ರಸ್ತೆ": "hosur road", "ಹೊಸೂರ್ ರೋಡ್": "hosur road",
    "ಕೆ ಆರ್ ಪುರಂ": "kr puram", "ಕೆಆರ್ ಪುರಂ": "kr puram", "ಕೆ.ಆರ್.ಪುರಂ": "kr puram",
    "ಬಿಟಿಎಂ ಲೇಔಟ್": "btm layout", "ಎಚ್ಎಸ್ಆರ್ ಲೇಔಟ್": "hsr layout",
    "ಬೀದಿ ದೀಪ": "street light", "ಬೀದಿ ದೀಪಗಳು": "street lights", "ಸ್ಟ್ರೀಟ್ ಲೈಟ್": "street light",
    "ಕೆಲಸ ಮಾಡ್ತಿಲ್ಲ": "not working", "ಕೆಲಸ ಮಾಡುತ್ತಿಲ್ಲ": "not working", "ಉರಿಯುತ್ತಿಲ್ಲ": "not working",
    "ನೀರು ಬರ್ತಿಲ್ಲ": "neeru barthilla", "ನೀರು ಬರುತ್ತಿಲ್ಲ": "neeru barthilla", "ನೀರು ಇಲ್ಲ": "water supply illa",
    "ನೀರು ನಿಂತಿದೆ": "water logging", "ಪೈಪ್ ಒಡೆದಿದೆ": "pipe burst", "ಪೈಪ್ ಲೀಕ್": "pipe leak",
    "ಕರೆಂಟ್ ತಂತಿ": "current wire", "ವಿದ್ಯುತ್ ತಂತಿ": "electric wire", "ಲೈವ್ ವೈರ್": "live wire",
    "ಕಸ ತೆಗೆದಿಲ್ಲ": "garbage not collected", "ಕಸ ಎತ್ತಿಲ್ಲ": "garbage not collected",
    "ಸತ್ತ ನಾಯಿ": "dead dog", "ಸತ್ತ ಪ್ರಾಣಿ": "dead animal", "ಕೆಟ್ಟ ವಾಸನೆ": "bad smell",
    "ಸರಿ ಮಾಡಿಲ್ಲ": "not repaired", "ಸರಿ ಮಾಡಿಲ್ಲಾ": "not repaired", "ರಿಪೇರಿ ಮಾಡಿಲ್ಲ": "not repaired",
    "ಸರಿ ಮಾಡಿದ್ದಾರೆ": "repaired", "ಸರಿ ಮಾಡಿದಾರೆ": "repaired", "ಸರಿ ಮಾಡಿದ್ರು": "repaired",
    "ರಿಪೇರಿ ಆಗಿದೆ": "repaired", "ರಿಪೇರಿ ಮಾಡಿದ್ದಾರೆ": "repaired", "ತೆಗೆದು ಹಾಕಿದ್ದಾರೆ": "removed",
}

WORDS = {
    # places (gazetteer aliases)
    "ಮೆಜೆಸ್ಟಿಕ್": "majestic", "ಹೆಬ್ಬಾಳ": "hebbal", "ಹೆಬ್ಬಾಳ್": "hebbal", "ಜಯನಗರ": "jayanagar",
    "ಕೋರಮಂಗಲ": "koramangala", "ಕೋರಮಂಗಳ": "koramangala", "ಇಂದಿರಾನಗರ": "indiranagar",
    "ವೈಟ್ಫೀಲ್ಡ್": "whitefield", "ಮಲ್ಲೇಶ್ವರಂ": "malleshwaram",
    "ಮಲ್ಲೇಶ್ವರ": "malleshwaram", "ಬನಶಂಕರಿ": "banashankari", "ಯಶವಂತಪುರ": "yeshwanthpur",
    "ಯಶವಂತಪುರ್": "yeshwanthpur", "ಮಾರತಹಳ್ಳಿ": "marathahalli", "ಮಾರತ್ತಹಳ್ಳಿ": "marathahalli",
    "ಕೃಷ್ಣರಾಜಪುರ": "krishnarajapuram", "ಕೃಷ್ಣರಾಜಪುರಂ": "krishnarajapuram", "ಬಿಟಿಎಂ": "btm",
    "ಎಚ್ಎಸ್ಆರ್": "hsr", "ಸಿಲ್ಕ್ಬೋರ್ಡ್": "silkboard",
    "ಸಿಲ್ಕ್": "silk", "ಬೋರ್ಡ್": "board", "ಸಿಟಿ": "city", "ಲೇಔಟ್": "layout", "ಜಂಕ್ಷನ್": "junction",
    "ಬಸ್": "bus", "ಸ್ಟ್ಯಾಂಡ್": "stand", "ನಿಲ್ದಾಣ": "station", "ಶಾಲೆ": "school", "ಆಸ್ಪತ್ರೆ": "hospital",
    # issues
    "ಗುಂಡಿ": "gundi", "ಗುಂಡಿಗಳು": "potholes", "ರಸ್ತೆ": "road", "ರೋಡ್": "road", "ಫುಟ್ಪಾತ್": "footpath",
    "ಕಸ": "kasa", "ಕಸದ": "garbage", "ತ್ಯಾಜ್ಯ": "waste", "ನೀರು": "neeru", "ನೀರಿನ": "water",
    "ಪೈಪ್": "pipe", "ಚರಂಡಿ": "drain", "ಒಳಚರಂಡಿ": "sewage", "ಮ್ಯಾನ್ಹೋಲ್": "manhole",
    "ಪ್ರವಾಹ": "flooding", "ಮಳೆ": "rain", "ದೀಪ": "light", "ಲೈಟ್": "light", "ಕಂಬ": "pole",
    "ಕರೆಂಟ್": "current", "ವಿದ್ಯುತ್": "electricity", "ತಂತಿ": "wire", "ವೈರ್": "wire",
    "ಟ್ರಾನ್ಸ್ಫಾರ್ಮರ್": "transformer", "ಶಾಕ್": "shock",
    "ಸೊಳ್ಳೆ": "mosquito", "ಸೊಳ್ಳೆಗಳು": "mosquitoes", "ವಾಸನೆ": "smell", "ನಾಯಿ": "dog", "ಮರ": "tree",
    # hazard / state
    "ಬೆಂಕಿ": "fire", "ಹೊಗೆ": "smoke", "ಕಿಡಿ": "sparking", "ಬಿದ್ದಿದೆ": "fallen",
    "ನೇತಾಡ್ತಿದೆ": "hanging", "ನೇತಾಡುತ್ತಿದೆ": "hanging", "ಅಪಾಯ": "danger", "ಅಪಾಯಕಾರಿ": "danger",
    "ತುಂಬಿ": "overflow", "ತುಂಬಿದೆ": "overflow", "ಬ್ಲಾಕ್": "blocked", "ಒಡೆದಿದೆ": "burst", "ಲೀಕ್": "leak",
    # function words (same spellings as the training data)
    "ಹತ್ರ": "hatra", "ಹತ್ತಿರ": "hatra", "ಅಲ್ಲಿ": "alli", "ಇದೆ": "ide", "ಆಯ್ತು": "aaytu", "ಆಗಿದೆ": "aagide",
    "ಇಲ್ಲ": "illa", "ಬರ್ತಿಲ್ಲ": "barthilla", "ಆಗಿಲ್ಲ": "aagilla", "ಮಾಡಿಲ್ಲ": "maadilla", "ಇನ್ನೂ": "innu",
    "ಇನ್ನು": "innu", "ಸರಿ": "sari", "ತುಂಬಾ": "thumba", "ಜಾಸ್ತಿ": "jaasti", "ದೊಡ್ಡ": "big", "ಬೇಗ": "urgent",
    "ದಯವಿಟ್ಟು": "please", "ಯಾರೂ": "yaaru", "ನೋಡ್ತಿಲ್ಲ": "nodtilla", "ಮೇಲೆ": "mele", "ಮಕ್ಕಳು": "children",
    "ದಿನ": "dina", "ದಿನದಿಂದ": "dina inda", "ದಿನಗಳಿಂದ": "dinagalinda", "ವಾರ": "vaara", "ವಾರದಿಂದ": "vaara inda",
    "ತಿಂಗಳು": "month", "ತಿಂಗಳಿಂದ": "month", "ನಿನ್ನೆ": "yesterday", "ಇವತ್ತು": "today", "ಇಂದು": "today",
    "ಒಂದು": "one", "ಎರಡು": "two", "ಮೂರು": "three", "ನಾಲ್ಕು": "four", "ಐದು": "five", "ಆರು": "six",
    "ಏಳು": "seven", "ಹತ್ತು": "ten",
}

# longest first; the stem must be in WORDS for the split to be used
SUFFIXES = [("ದಲ್ಲಿ", "alli"), ("ನಲ್ಲಿ", "alli"), ("ಯಲ್ಲಿ", "alli"), ("ಲ್ಲಿ", "alli"), ("ದಿಂದ", "inda"),
            ("ನಿಂದ", "inda"), ("ಯಿಂದ", "inda"), ("ಕ್ಕೆ", "ge"), ("ಗೆ", "ge"), ("ದ", ""), ("ನ", "")]

_PIECE_RX = re.compile(
    "(" + "|".join(re.escape(p) for p in sorted(PHRASES, key=len, reverse=True)) + ")"
    + "|([\u0c80-\u0cff\u200c\u200d]+)|(.)", re.S)
PUNCT = set(",.!?;:")


def has_kannada(text: str) -> bool:
    return bool(KN_CHARS.search(text or ""))


def _rule(word: str) -> str:
    if sanscript is None:
        return word
    r = transliterate(word, sanscript.KANNADA, sanscript.ITRANS)
    r = r.replace("A", "aa").replace("I", "ee").replace("U", "oo").replace("è", "e").replace("ò", "o")
    r = r.replace("M", "n").replace("~N", "n").replace("~n", "n").replace(".", "")
    r = re.sub(r"[^A-Za-z]", "", r).lower()
    return r or word


def _word(w: str) -> str:
    w = w.replace("\u200c", "").replace("\u200d", "")
    if w in WORDS:
        return WORDS[w]
    for suf, roman in SUFFIXES:
        if w.endswith(suf) and w[: -len(suf)] in WORDS:
            return (WORDS[w[: -len(suf)]] + " " + roman).strip()
    return _rule(w)


def romanize_map(text: str):
    """Return (romanized text, omap). omap[i] = (start, end) in the ORIGINAL text for roman char i,
    so an entity found in the romanized text can be shown in the citizen's own script."""
    if not has_kannada(text):
        return text, [(i, i + 1) for i in range(len(text))]
    text = text.translate(KN_DIGITS)  # same length, so offsets stay valid
    chars = []  # (char, o_start, o_end)

    def put(s, o0, o1):
        for ch in s:
            if ch.isspace():
                if not chars or chars[-1][0] == " ":
                    continue
                ch = " "
            elif ch in PUNCT and chars and chars[-1][0] == " ":
                chars.pop()
            chars.append((ch, o0, o1))

    for m in _PIECE_RX.finditer(text):
        o0, o1 = m.span()
        if m.group(3) is not None:
            ch = m.group(3)
            put(ch, o0, o1)
            continue
        roman = PHRASES[m.group(1)] if m.group(1) else _word(m.group(2))
        put(" ", o0, o0)
        words = m.group(0).split(" ")
        if m.group(1) and len(words) == len(roman.split(" ")):
            # phrase with one roman word per Kannada word: keep word-level offsets
            cur = o0
            for w, r in zip(words, roman.split(" ")):
                put(r, cur, cur + len(w))
                put(" ", cur + len(w), cur + len(w))
                cur += len(w) + 1
        else:
            put(roman, o0, o1)
        put(" ", o1, o1)
    while chars and chars[-1][0] == " ":
        chars.pop()
    return "".join(c for c, _, _ in chars), [(a, b) for _, a, b in chars]


def romanize(text: str) -> str:
    """Convert Kannada-script words to romanized Kannada; leave everything else untouched."""
    return romanize_map(text)[0]


def strip_suffix(word: str) -> str:
    """ಜಯನಗರದಲ್ಲಿ -> ಜಯನಗರ, ದಿನದಿಂದ -> ದಿನ (only when the stem is a known word)."""
    for suf, _ in SUFFIXES:
        if word.endswith(suf) and word[: -len(suf)] in WORDS:
            return word[: -len(suf)]
    return word


def original_span(text: str, omap, start: int, end: int) -> str:
    """Text in the citizen's own script behind romanized characters [start, end), without case endings."""
    if not omap or start >= end or end > len(omap):
        return text[start:end]
    span = text[min(a for a, _ in omap[start:end]): max(b for _, b in omap[start:end])]
    if has_kannada(span):
        parts = span.split(" ")
        parts[-1] = strip_suffix(parts[-1])
        span = " ".join(parts)
    return span
