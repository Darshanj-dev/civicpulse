"""Generate a SYNTHETIC Kannada-English complaint set for demo training.
Every row is marked source_type=synthetic. Not real public posts - do not report its scores as real accuracy."""
import csv
import random

random.seed(7)
PLACES = ["Silk Board", "Majestic", "Hebbal", "KR Puram", "Marathahalli", "Koramangala", "Indiranagar",
          "Jayanagar", "Whitefield", "Electronic City", "BTM Layout", "HSR Layout", "Yeshwanthpur",
          "Banashankari", "MG Road", "Malleshwaram", "our street", "near bus stand", "main road"]
TIME = ["2 days", "3 days", "1 week", "4 dina inda", "since yesterday", "10 days", "one month", "today"]
NEAR = ["hatra", "near", "alli", "opposite", "behind", "hathra"]
TAIL = ["", " pls check", " sir pls help", " yaaru nodtilla", " thumba problem aagide", " plz fix", " innu sari maadilla"]

T = {
    "ROADS": [("{p} {n} huge pothole, {t} aaytu", "MEDIUM"), ("big gundi on road {n} {p}, bike slip aaytu", "HIGH"),
              ("roadalli pothole ide {p}, {t}", "MEDIUM"), ("footpath broken {n} {p}", "LOW"),
              ("road damage {p} {n}, accident aagbahudu", "HIGH"), ("small crack on road {p}", "LOW")],
    "WASTE": [("garbage not collected {p} {t}", "LOW"), ("kasa ella road mele {p}, smell jaasti", "MEDIUM"),
              ("garbage vehicle barthilla {p} {t}", "LOW"), ("dumping of waste {n} {p}", "MEDIUM"),
              ("trash pile {p} {n}, dogs ella", "MEDIUM")],
    "WATER": [("water supply illa {p} {t}", "HIGH"), ("neeru barthilla {p} {t}", "HIGH"),
              ("pipe burst {n} {p}, water waste aagthide", "HIGH"), ("low water pressure {p}", "LOW"),
              ("water leak {p} {n} {t}", "MEDIUM"), ("dirty water coming {p}", "HIGH")],
    "DRAINAGE": [("drain blocked {p} {n}", "MEDIUM"), ("road flooding {p} after rain", "HIGH"),
                 ("manhole open {n} {p}", "HIGH"), ("sewage overflow {p} {t}", "HIGH"),
                 ("water logging {p} {n}", "MEDIUM")],
    "STREETLIGHT": [("streetlight not working {p} {t}", "LOW"), ("street light off {n} {p}, thumba dark", "MEDIUM"),
                    ("lamp post damaged {p}", "LOW"), ("no street lights {p} {t}", "MEDIUM")],
    "ELECTRICITY": [("live wire hanging {n} {p}", "CRITICAL"), ("current wire road mele bidde ide {p}", "CRITICAL"),
                    ("transformer sparking {p} {n}", "CRITICAL"), ("power cut {p} {t}", "MEDIUM"),
                    ("exposed wires {n} {p}, kids play there", "CRITICAL"), ("electric pole tilted {p}", "HIGH")],
    "PUBLIC_HEALTH": [("mosquitoes everywhere {p}, stagnant water", "MEDIUM"), ("dead dog on road {p} {t}", "MEDIUM"),
                      ("bad smell {p} {n}, health problem", "MEDIUM"), ("stagnant water {p} {t}, dengue fear", "HIGH")],
    "OTHER_REVIEW": [("tree branch {n} {p}", "UNKNOWN"), ("noise from construction {p}", "LOW"),
                     ("encroachment {n} {p}", "LOW"), ("stray cattle {p}", "LOW")],
}
PER_DEPT = 30

rows = []
for dept, temps in T.items():
    for i in range(PER_DEPT):
        tpl, urg = temps[i % len(temps)]
        text = tpl.format(p=random.choice(PLACES), n=random.choice(NEAR), t=random.choice(TIME)) + random.choice(TAIL)
        if random.random() < 0.3:
            text = text.lower()
        rows.append({"text": text, "department": dept, "urgency": urg, "status": "final", "source_type": "synthetic"})
random.shuffle(rows)

with open("data/labels_synthetic.csv", "w", newline="") as f:
    w = csv.DictWriter(f, fieldnames=["text", "department", "urgency", "status", "source_type"])
    w.writeheader()
    w.writerows(rows)
print(f"Wrote {len(rows)} SYNTHETIC rows to data/labels_synthetic.csv")
