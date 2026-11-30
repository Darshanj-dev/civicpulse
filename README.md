<div align="center">

# 📍 CivicPulse

**Kannada–English civic complaint intelligence for Bengaluru**

Turns informal, code-mixed citizen complaints into structured, explainable, prioritised work items, and spots when several people are reporting the same physical problem.

![Python](https://img.shields.io/badge/Python-3.11-3776AB?logo=python&logoColor=white)
![FastAPI](https://img.shields.io/badge/FastAPI-backend-009688?logo=fastapi&logoColor=white)
![Kotlin](https://img.shields.io/badge/Kotlin-Jetpack%20Compose-7F52FF?logo=kotlin&logoColor=white)
![scikit-learn](https://img.shields.io/badge/scikit--learn-TF--IDF%20%2B%20LR-F7931E?logo=scikitlearn&logoColor=white)
![mBERT](https://img.shields.io/badge/mBERT-fine--tuned-FFD21E)
![Status](https://img.shields.io/badge/status-prototype-yellow)

*PS2 · Natural Language Processing (24CSE154)*

</div>

---

## The problem

Citizens report civic issues in Romanized Kannada, Kannada script, English, or all three in one sentence:

> **"Silk Board hatra huge pothole, 3 days aaytu"**

A keyword search or an English-only classifier misses most of this. Officers still have to work out *what* the problem is, *where* it is, *who* owns it, *how urgent* it is, and *whether someone already reported it*.

CivicPulse does that first pass and shows its evidence. **An officer always makes the final decision.**

## What it does

| Input | CivicPulse output |
|---|---|
| `Silk Board hatra huge pothole, 3 days aaytu` | **KN** tags on *hatra*, *aaytu* · Kannada script · location **Silk Board** (approximate) · issue **pothole** · duration **3 days** · **ROADS** / **MEDIUM** · explanation |
| `big pothole near silk board junction since 3 days` | Flagged as a **possible duplicate** of the first report |
| `huge pothole near Hebbal 3 days aaytu` | Same issue, different place: **kept separate** |
| `live wire hanging near Majestic bus stand` | ⚠️ **Urgent human review**, ELECTRICITY / CRITICAL, with emergency advice |
| `wire repaired yesterday near Majestic` | **No hazard**: the safety rule reads negation and resolution |

## Architecture

```mermaid
flowchart LR
    A[Android app<br/>Kotlin · Compose] -->|HTTP / JSON| B[FastAPI backend]
    B --> C[Privacy redaction]
    C --> D[Word language ID<br/>char n-gram LR]
    D --> E[Normalization +<br/>Kannada transliteration]
    E --> F[Entity extraction<br/>gazetteer + lexicon]
    F --> G[Department + urgency<br/>TF-IDF + LR]
    G --> H[Safety rule<br/>negation-aware]
    H --> I[Duplicate matching<br/>cosine + issue/distance/time gates]
    I --> J[(SQLite)]
    K[Google Colab<br/>mBERT fine-tuning] -.metrics.-> B
```

## App screens

| Screen | Purpose |
|---|---|
| **Command** | Open reports, active hazards, unknown locations, incidents, workload by department, area and status |
| **Intake** | Live analysis as you type, one-tap demo inputs, submit, CSV bulk import |
| **Track** | Citizen enters a reference (`CP-XXXXXXXX`) to see status and history |
| **Triage** | Hazards first, then urgency; officers correct labels and update status, all logged |
| **Map** | Approximate landmark pins; unclear places go to an unknown-location queue instead of being guessed |
| **Incident** | Merge reports of the same problem, split or undo, full audit trail |
| **NLP Lab** | Classical vs transformer on six tasks, selective prediction, stress test, failure gallery |
| **Settings** | Backend address (emulator, phone on Wi-Fi, or hosted server) |

## NLP pipeline

| Task | Classical approach | Transformer approach |
|---|---|---|
| Word language ID | Character 2–5 gram TF-IDF + logistic regression | mBERT token head *(not run)* |
| Normalization | Dictionary + rules; negations and landmarks protected; Kannada transliteration | IndicXlit *(not run)* |
| Entity extraction | Landmark gazetteer, issue lexicon, duration patterns, hazard detection | mBERT BIO tagger *(not run)* |
| Department | Word 1–2 gram + char 3–5 gram TF-IDF + logistic regression | Fine-tuned `bert-base-multilingual-cased` |
| Urgency | Same, separate model | Fine-tuned `bert-base-multilingual-cased` |
| Duplicates | Char TF-IDF cosine + same issue + ≤150 m + ≤72 h | multilingual-E5-small *(optional)* |

## Results

> ⚠️ **All numbers below come from team-generated synthetic data** (240 complaints, plus hand-written stress and duplicate sets). They show that the pipeline works end to end. **They are not real-world accuracy.**

| Task | Metric | Classical | Baseline | Transformer |
|---|---|---|---|---|
| Language ID | macro-F1, unseen spellings | **0.90** | 0.06 (rule lexicon) | not run |
| Normalization | dictionary exact match | 1.00 | 1.00 protected tokens kept | not run |
| Location extraction | accuracy, stress set | 1.00 | – | not run |
| Department | macro-F1, validation | 1.00 | – | 0.27 |
| Urgency | macro-F1, validation | 1.00 | – | 0.26 |
| Duplicates | pair F1 | **0.72** (0 false merges) | 0.03 (cosine only, 20 false merges) | optional |

**Stress test:** 41 of 45 checks pass. The four genuine failures:

1. *"live wire was hanging last week but BESCOM fixed it"* → flagged as an active hazard (historical hazard)
2. *"Silk Board hathraa dodda gundi, 3 dina aitu"* → routed to WATER instead of ROADS (unseen spelling)
3. Kannada-script pothole complaint → routed to DRAINAGE instead of ROADS
4. *"my neighbour plays loud music at night"* → routed to STREETLIGHT instead of OTHER_REVIEW (out of scope)

**Why mBERT scored lower:** 168 training examples and about 33 training steps is far too little for a 180M-parameter model, and template-based synthetic text favours keyword features. On small data the simpler model won, which the brief accepts as a valid result.

## Getting started

### Backend

```bash
cd backend
python3.11 -m venv .venv
.venv/bin/pip install -r requirements.txt
.venv/bin/python make_synthetic.py
.venv/bin/python train.py --labels data/labels_synthetic.csv
.venv/bin/python lid.py
.venv/bin/python evaluate.py --labels data/labels_synthetic.csv
.venv/bin/uvicorn main:app --host 0.0.0.0 --port 8000
```

API docs: <http://127.0.0.1:8000/docs>

### Android app

1. Open `android-app/` in Android Studio and press **Run**.
2. The emulator reaches the laptop at `http://10.0.2.2:8000` (the default).
3. On a real phone, open **Settings** in the app and enter `http://<laptop Wi-Fi IP>:8000` (same network, server started with `--host 0.0.0.0`).

### mBERT (Google Colab)

Open `notebooks/train_mbert_colab.ipynb`, choose a **T4 GPU** runtime, upload `labels.csv` and `nlp.py`, and run all cells. Put the downloaded `metrics_transformer.json` into `backend/models/`.

### Hidden test predictions

```bash
.venv/bin/python predict.py --input hidden.csv --output predictions.csv --id-col id --text-col text
```

## Label scheme

**Departments:** `ROADS` · `WASTE` · `WATER` · `DRAINAGE` · `STREETLIGHT` · `ELECTRICITY` · `PUBLIC_HEALTH` · `OTHER_REVIEW`

**Urgency:** `LOW` (routine) · `MEDIUM` (sustained disruption) · `HIGH` (serious disruption or credible risk) · `CRITICAL` (plausible immediate threat to life) · `UNKNOWN`

## API

| Method | Endpoint | Purpose |
|---|---|---|
| `POST` | `/complaints/analyze` | Preview analysis, nothing stored |
| `POST` | `/complaints` | Analyze and save, returns a reference ID |
| `GET` | `/complaints/{id}` · `/complaints/{id}/timeline` | Citizen tracking |
| `PATCH` | `/complaints/{id}/review` | Officer correction or status change (logged) |
| `POST` | `/incidents/merge` · `/incidents/{id}/split` | Incident fusion and undo |
| `GET` | `/incidents` · `/analytics` · `/dashboard/*` | Dashboard data |
| `GET` | `/health` | Model readiness |

## Repository layout

```
civicpulse/
├── backend/        FastAPI app and NLP pipeline (nlp, lid, classify, train, evaluate, predict)
├── android-app/    Kotlin + Jetpack Compose client (8 screens)
└── notebooks/      mBERT fine-tuning notebook for Google Colab
```

## Responsible use

- **Privacy:** phone numbers, emails and @handles are removed **before** anything is stored.
- **No guessing:** unclear locations are never pinned; low-confidence predictions go to human review.
- **Safety:** hazards are flagged for urgent *human* review; the app tells people to call **112** or **1912** (BESCOM) in immediate danger.
- **Prototype only:** it does not submit real government tickets or dispatch emergency services, and is not affiliated with any government body.
- **Coverage:** hotspot counts show reporting activity, not true prevalence.

## Limitations and next steps

- Replace synthetic training data with ~1,000 labelled real public posts and measure inter-annotator agreement.
- Run the transformer comparison for language ID, extraction and normalization.
- Expand the landmark gazetteer and use ward boundaries.
- Add authentication and a production database before any public deployment.

## References

- LinCE (LREC 2020) and GLUECoS (ACL 2020): code-switching benchmarks, used as method references
- CoLI-Kanglish (ICON 2022): Kannada–English word-level language ID
- AI4Bharat IndicXlit / Aksharantar: Indic transliteration
- `google-bert/bert-base-multilingual-cased` · `intfloat/multilingual-e5-small`

## Model

Our own trained classifiers (TF-IDF + Logistic Regression), no LLM. Details: [MODEL.md](MODEL.md)
