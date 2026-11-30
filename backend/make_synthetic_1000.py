"""Generate 1000 more SYNTHETIC complaints (data/labels_synthetic_1000.csv) and merge with the
first 240 into data/labels_all.csv (1240 rows). 125 per department; ~35% Kanglish, ~35% English,
~30% Kannada script. Rows matching the mock hidden test are dropped. source_type=synthetic_v2.
"""
import csv
import random
from pathlib import Path

SEED = 2026
N_PER_DEPT = 125
OUT = Path(__file__).parent / "data" / "labels_synthetic_1000.csv"
ALL = Path(__file__).parent / "data" / "labels_all.csv"
FIRST = Path(__file__).parent / "data" / "labels_synthetic.csv"
MOCK = Path(__file__).parent / "mock" / "mock_hidden_gold.csv"

PLACES = ["Silk Board", "Majestic", "Hebbal", "KR Puram", "Marathahalli", "Koramangala", "Indiranagar",
          "Jayanagar", "Whitefield", "Electronic City", "BTM Layout", "HSR Layout", "Yeshwanthpur",
          "Banashankari", "MG Road", "Malleshwaram", "Hosur Road"]
PLACES_KN = {"Silk Board": "ಸಿಲ್ಕ್ ಬೋರ್ಡ್", "Majestic": "ಮೆಜೆಸ್ಟಿಕ್", "Hebbal": "ಹೆಬ್ಬಾಳ", "KR Puram": "ಕೆಆರ್ ಪುರಂ",
             "Marathahalli": "ಮಾರತಹಳ್ಳಿ", "Koramangala": "ಕೋರಮಂಗಲ", "Indiranagar": "ಇಂದಿರಾನಗರ",
             "Jayanagar": "ಜಯನಗರ", "Whitefield": "ವೈಟ್ಫೀಲ್ಡ್", "Electronic City": "ಎಲೆಕ್ಟ್ರಾನಿಕ್ ಸಿಟಿ",
             "BTM Layout": "ಬಿಟಿಎಂ ಲೇಔಟ್", "HSR Layout": "ಎಚ್ಎಸ್ಆರ್ ಲೇಔಟ್", "Yeshwanthpur": "ಯಶವಂತಪುರ",
             "Banashankari": "ಬನಶಂಕರಿ", "MG Road": "ಎಂಜಿ ರಸ್ತೆ", "Malleshwaram": "ಮಲ್ಲೇಶ್ವರಂ", "Hosur Road": "ಹೊಸೂರು ರಸ್ತೆ"}
UNKNOWN_PLACES = ["our street", "4th cross", "near the temple", "behind the school", "our layout", "main road"]
UNKNOWN_KN = ["ನಮ್ಮ ಬೀದಿ", "ನಮ್ಮ ಏರಿಯಾ", "ದೇವಸ್ಥಾನದ ಹತ್ರ", "ಶಾಲೆ ಹಿಂದೆ"]

T_EN = ["2 days", "3 days", "a week", "10 days", "since Monday", "two weeks", "since yesterday", "one month"]
T_KG = ["2 dina inda", "3 dina aaytu", "ondu vaara aaytu", "10 dina inda", "ninne inda", "ondu tingalu aaytu"]
T_KN = ["ಎರಡು ದಿನದಿಂದ", "ಮೂರು ದಿನ ಆಯ್ತು", "ಒಂದು ವಾರ ಆಯ್ತು", "ನಿನ್ನೆಯಿಂದ", "ಹತ್ತು ದಿನದಿಂದ"]
NEAR_EN = ["near", "at", "opposite", "next to", "in"]
NEAR_KG = ["hatra", "alli", "pakka", "hathra", "mundhe"]
TAIL_EN = ["", " please fix", " nobody is responding", " kindly look into it", " very bad condition", " pls help"]
TAIL_KG = ["", " bega sari maadi", " yaaru kelthilla", " thumba kasta aagide", " pls check maadi", " sir pls"]
TAIL_KN = ["", " ದಯವಿಟ್ಟು ಬೇಗ ಸರಿ ಮಾಡಿ", " ಯಾರೂ ನೋಡ್ತಿಲ್ಲ", " ತುಂಬಾ ಕಷ್ಟ ಆಗಿದೆ"]

T = {
    "ROADS": {
        "en": [("pothole {n} {p} for {t}", "MEDIUM"), ("road completely broken {n} {p}", "MEDIUM"),
               ("deep pothole {n} {p}, two bikers fell today", "HIGH"), ("footpath slabs broken {n} {p}", "MEDIUM"),
               ("road dug up and left open {n} {p} for {t}", "HIGH"), ("speed breaker damaged {n} {p}", "LOW"),
               ("cracks all over the road {n} {p}", "LOW")],
        "kg": [("{p} {n} road full gundi {t}", "MEDIUM"), ("{p} {n} dodda gundi, bike biddu hogtide", "HIGH"),
               ("road kettogide {p} {n} {t}", "MEDIUM"), ("{p} footpath odedu hogide", "MEDIUM"),
               ("{p} {n} road agedu hagge bittidare {t}", "HIGH")],
        "kn": [("{p} ಹತ್ರ ರಸ್ತೆಯಲ್ಲಿ ದೊಡ್ಡ ಗುಂಡಿ ಇದೆ {t}", "MEDIUM"), ("{p} ರಸ್ತೆ ಹಾಳಾಗಿದೆ {t}", "MEDIUM"),
               ("{p} ಹತ್ರ ಗುಂಡಿಯಿಂದ ಬೈಕ್ ಬಿದ್ದಿದೆ", "HIGH"), ("{p} ಫುಟ್ಪಾತ್ ಹಾಳಾಗಿದೆ", "LOW")],
    },
    "WASTE": {
        "en": [("garbage not collected {n} {p} for {t}", "LOW"), ("huge garbage pile {n} {p}, stray dogs everywhere", "MEDIUM"),
               ("people dumping waste on the road {n} {p}", "LOW"), ("garbage truck has not come to {p} for {t}", "LOW"),
               ("waste overflowing from bins {n} {p}, unbearable smell", "MEDIUM"), ("construction debris dumped {n} {p}", "LOW")],
        "kg": [("{p} {n} kasa ethilla {t}", "LOW"), ("kasa raashi {p} {n}, naayi jaasti", "MEDIUM"),
               ("{p} kasa gaadi barlilla {t}", "LOW"), ("{p} {n} kasa ella road mele, smell thumba", "MEDIUM")],
        "kn": [("{p} ಹತ್ರ ಕಸ ತೆಗೆದಿಲ್ಲ {t}", "LOW"), ("{p} ರಸ್ತೆ ಮೇಲೆ ಕಸ ತುಂಬಿದೆ ಕೆಟ್ಟ ವಾಸನೆ", "MEDIUM"),
               ("{p} ಕಸದ ಗಾಡಿ ಬಂದಿಲ್ಲ {t}", "LOW")],
    },
    "WATER": {
        "en": [("no water supply in {p} for {t}", "HIGH"), ("water pipe burst {n} {p}, water wasting", "HIGH"),
               ("very low water pressure in {p} {t}", "MEDIUM"), ("dirty muddy water coming in taps at {p}", "HIGH"),
               ("water leak from main line {n} {p}", "MEDIUM"), ("Cauvery water not coming to {p} since {t}", "HIGH")],
        "kg": [("{p} alli water supply illa {t}", "HIGH"), ("{p} {n} neeru barthilla {t}", "HIGH"),
               ("{p} {n} pipe odedu neeru waste aagtide", "HIGH"), ("{p} neeru kalushita aagide, kudiyoke aagalla", "HIGH"),
               ("{p} water pressure kammi {t}", "MEDIUM")],
        "kn": [("{p} ಅಲ್ಲಿ ನೀರು ಬರ್ತಿಲ್ಲ {t}", "HIGH"), ("{p} ಹತ್ರ ಪೈಪ್ ಒಡೆದಿದೆ ನೀರು ಪೋಲಾಗ್ತಿದೆ", "HIGH"),
               ("{p} ನೀರು ಕೊಳಕಾಗಿ ಬರ್ತಿದೆ", "HIGH")],
    },
    "DRAINAGE": {
        "en": [("drain blocked {n} {p}, water on the road", "MEDIUM"), ("road flooded {n} {p} after the rain", "HIGH"),
               ("sewage overflowing {n} {p} for {t}", "HIGH"), ("open manhole {n} {p}, very dangerous", "HIGH"),
               ("storm water drain clogged {n} {p}", "MEDIUM"), ("waterlogging {n} {p} every time it rains", "MEDIUM")],
        "kg": [("{p} {n} drain block aagide {t}", "MEDIUM"), ("male banda mele {p} road ella neeru", "HIGH"),
               ("{p} {n} sewage overflow aagtide", "HIGH"), ("{p} {n} manhole open ide, accident aagbahudu", "HIGH")],
        "kn": [("{p} ಹತ್ರ ಚರಂಡಿ ಬ್ಲಾಕ್ ಆಗಿದೆ", "MEDIUM"), ("{p} ಮಳೆ ನೀರು ರಸ್ತೆಯಲ್ಲಿ ನಿಂತಿದೆ", "HIGH"),
               ("{p} ಒಳಚರಂಡಿ ತುಂಬಿ ಹರಿತಿದೆ {t}", "HIGH")],
    },
    "STREETLIGHT": {
        "en": [("streetlight not working {n} {p} for {t}", "LOW"), ("whole road dark {n} {p}, no street lights", "MEDIUM"),
               ("street lamp flickering {n} {p}", "LOW"), ("street lights off {n} {p}, unsafe for women at night", "MEDIUM"),
               ("streetlight pole light broken {n} {p}", "LOW")],
        "kg": [("{p} {n} street light illa {t}", "LOW"), ("{p} road full dark, light hogide", "MEDIUM"),
               ("{p} {n} streetlight kelsa maadtilla {t}", "LOW"), ("raatri {p} thumba dark, street light haaki", "MEDIUM")],
        "kn": [("{p} ಹತ್ರ ಬೀದಿ ದೀಪ ಕೆಲಸ ಮಾಡ್ತಿಲ್ಲ {t}", "LOW"), ("{p} ರಾತ್ರಿ ತುಂಬಾ ಕತ್ತಲು ಬೀದಿ ದೀಪ ಇಲ್ಲ", "MEDIUM")],
    },
    "ELECTRICITY": {
        "en": [("live wire hanging {n} {p}", "CRITICAL"), ("transformer sparking {n} {p}, people scared", "CRITICAL"),
               ("electric wire fallen on the road {n} {p}", "CRITICAL"), ("power cut in {p} for {t}", "MEDIUM"),
               ("electric pole leaning {n} {p}", "HIGH"), ("frequent power cuts in {p} {t}", "MEDIUM"),
               ("exposed wires {n} {p} near children", "CRITICAL")],
        "kg": [("{p} {n} current wire road mele biddide", "CRITICAL"), ("{p} {n} transformer sparking aagtide", "CRITICAL"),
               ("{p} alli current illa {t}", "MEDIUM"), ("{p} {n} electric kamba baagide", "HIGH"),
               ("{p} power cut thumba {t}", "MEDIUM")],
        "kn": [("{p} ಹತ್ರ ಕರೆಂಟ್ ತಂತಿ ಬಿದ್ದಿದೆ", "CRITICAL"), ("{p} ಟ್ರಾನ್ಸ್ಫಾರ್ಮರ್ ಹತ್ರ ಕಿಡಿ ಬರ್ತಿದೆ", "CRITICAL"),
               ("{p} ಅಲ್ಲಿ ಕರೆಂಟ್ ಇಲ್ಲ {t}", "MEDIUM")],
    },
    "PUBLIC_HEALTH": {
        "en": [("mosquitoes everywhere {n} {p}, stagnant water", "MEDIUM"), ("dead dog lying {n} {p} for {t}", "MEDIUM"),
               ("dengue cases in {p}, stagnant water not cleared", "HIGH"), ("bad smell from open area {n} {p}", "LOW"),
               ("dead animal rotting {n} {p}", "MEDIUM")],
        "kg": [("{p} {n} solle jaasti, neeru nintide", "MEDIUM"), ("{p} {n} sattha naayi biddide {t}", "MEDIUM"),
               ("{p} dengue jaasti aagide, clean maadi", "HIGH"), ("{p} {n} ketta vaasane {t}", "LOW")],
        "kn": [("{p} ಸೊಳ್ಳೆ ಜಾಸ್ತಿ ಆಗಿದೆ ನೀರು ನಿಂತಿದೆ", "MEDIUM"), ("{p} ಹತ್ರ ಸತ್ತ ನಾಯಿ ಬಿದ್ದಿದೆ", "MEDIUM"),
               ("{p} ಕೆಟ್ಟ ವಾಸನೆ ಬರ್ತಿದೆ {t}", "LOW")],
    },
    "OTHER_REVIEW": {
        "en": [("tree branch about to fall {n} {p}", "UNKNOWN"), ("loud construction noise at night {n} {p}", "LOW"),
               ("illegal parking blocking the gate {n} {p}", "LOW"), ("stray cattle on the road {n} {p}", "LOW"),
               ("encroachment on footpath by shops {n} {p}", "LOW"), ("need a new bus shelter {n} {p}", "UNKNOWN")],
        "kg": [("{p} {n} mara bidtaa ide", "UNKNOWN"), ("{p} raatri construction noise jaasti", "LOW"),
               ("{p} {n} parking problem, gate block", "LOW"), ("{p} road mele dana kuri", "LOW")],
        "kn": [("{p} ಹತ್ರ ಮರ ಬೀಳೋ ಹಾಗಿದೆ", "UNKNOWN"), ("{p} ರಾತ್ರಿ ಶಬ್ದ ಜಾಸ್ತಿ", "LOW")],
    },
}
STYLE_WEIGHTS = [("kg", 0.35), ("en", 0.35), ("kn", 0.30)]


def make_row(rng, dept):
    style = rng.choices([s for s, _ in STYLE_WEIGHTS], [w for _, w in STYLE_WEIGHTS])[0]
    tpl, urg = rng.choice(T[dept][style])
    known = rng.random() > 0.12
    if style == "kn":
        place = PLACES_KN[rng.choice(PLACES)] if known else rng.choice(UNKNOWN_KN)
        text = tpl.format(p=place, n="", t=rng.choice(T_KN)) + rng.choice(TAIL_KN)
    elif style == "kg":
        place = rng.choice(PLACES) if known else rng.choice(UNKNOWN_PLACES)
        text = tpl.format(p=place, n=rng.choice(NEAR_KG), t=rng.choice(T_KG)) + rng.choice(TAIL_KG)
    else:
        place = rng.choice(PLACES) if known else rng.choice(UNKNOWN_PLACES)
        text = tpl.format(p=place, n=rng.choice(NEAR_EN), t=rng.choice(T_EN)) + rng.choice(TAIL_EN)
    if rng.random() < 0.15:
        text = text.lower()
    return " ".join(text.split()), urg


def main():
    rng = random.Random(SEED)
    blocked = set()
    for f in (FIRST, MOCK):
        if f.exists():
            with f.open(encoding="utf-8") as fh:
                blocked |= {r["text"].strip().lower() for r in csv.DictReader(fh)}
    rows, seen = [], set()
    for dept in T:
        made = 0
        while made < N_PER_DEPT:
            text, urg = make_row(rng, dept)
            key = text.lower()
            if key in seen or key in blocked:
                continue
            seen.add(key)
            rows.append({"text": text, "department": dept, "urgency": urg, "status": "final", "source_type": "synthetic_v2"})
            made += 1
    rng.shuffle(rows)
    fields = ["text", "department", "urgency", "status", "source_type"]
    with OUT.open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=fields)
        w.writeheader()
        w.writerows(rows)
    with FIRST.open(encoding="utf-8") as f:
        first = list(csv.DictReader(f))
    with ALL.open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=fields)
        w.writeheader()
        w.writerows([{k: r.get(k, "") for k in fields} for r in first] + rows)
    print(f"Wrote {len(rows)} new rows to {OUT.name} and {len(first) + len(rows)} total rows to {ALL.name}")


if __name__ == "__main__":
    main()


def make_row(rng, dept):
    style = rng.choices([s for s, _ in STYLE_WEIGHTS], [w for _, w in STYLE_WEIGHTS])[0]
    tpl, urg = rng.choice(T[dept][style])
    known = rng.random() > 0.12
    if style == "kn":
        place = PLACES_KN[rng.choice(PLACES)] if known else rng.choice(UNKNOWN_KN)
        text = tpl.format(p=place, n="", t=rng.choice(T_KN)) + rng.choice(TAIL_KN)
    elif style == "kg":
        place = rng.choice(PLACES) if known else rng.choice(UNKNOWN_PLACES)
        text = tpl.format(p=place, n=rng.choice(NEAR_KG), t=rng.choice(T_KG)) + rng.choice(TAIL_KG)
    else:
        place = rng.choice(PLACES) if known else rng.choice(UNKNOWN_PLACES)
        text = tpl.format(p=place, n=rng.choice(NEAR_EN), t=rng.choice(T_EN)) + rng.choice(TAIL_EN)
    if rng.random() < 0.15:
        text = text.lower()
    return " ".join(text.split()), urg


def main():
    rng = random.Random(SEED)
    blocked = set()
    for f in (FIRST, MOCK):
        if f.exists():
            with f.open(encoding="utf-8") as fh:
                blocked |= {r["text"].strip().lower() for r in csv.DictReader(fh)}
    rows, seen = [], set()
    for dept in T:
        made = 0
        while made < N_PER_DEPT:
            text, urg = make_row(rng, dept)
            key = text.lower()
            if key in seen or key in blocked:
                continue
            seen.add(key)
            rows.append({"text": text, "department": dept, "urgency": urg, "status": "final", "source_type": "synthetic_v2"})
            made += 1
    rng.shuffle(rows)
    fields = ["text", "department", "urgency", "status", "source_type"]
    with OUT.open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=fields)
        w.writeheader()
        w.writerows(rows)
    with FIRST.open(encoding="utf-8") as f:
        first = list(csv.DictReader(f))
    with ALL.open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=fields)
        w.writeheader()
        w.writerows([{k: r.get(k, "") for k in fields} for r in first] + rows)
    print(f"Wrote {len(rows)} new rows to {OUT.name} and {len(first) + len(rows)} total rows to {ALL.name}")


if __name__ == "__main__":
    main()
