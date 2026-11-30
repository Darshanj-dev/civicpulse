# Model

CivicPulse uses **its own trained models**. No large language model (LLM) runs in the product.

## 1. Department & urgency classifier (our model)
| | |
|---|---|
| **Type** | TF-IDF features + Logistic Regression (scikit-learn), one model per task |
| **Features** | word n-grams (1-2) + character n-grams (3-5), sublinear TF |
| **Classifier** | LogisticRegression(max_iter=2000, class_weight="balanced") |
| **Outputs** | department (8), urgency (5), confidence, top-3, evidence words |
| **Training data** | 1,240 synthetic Kannada-English complaints (backend/data/labels_all.csv) |
| **Split** | 70/15/15 train/val/test (868/186/186), stratified, seed 42 |
| **Code** | backend/classify.py (model), backend/train.py (training) |
| **Saved model** | backend/models/classical.joblib |

Why: fast, offline, strong on small data, explainable (every word has a weight).

## 2. Word language-ID model (our model)
| | |
|---|---|
| **Type** | character 2-5 gram TF-IDF + Logistic Regression |
| **Task** | tag each word KN / EN / MIXED, including unseen spellings |
| **Result** | macro-F1 0.899 vs 0.064 for a rule lexicon (364 unseen words) |
| **Code** | backend/lid.py -> backend/models/lid.joblib |

## 3. Safety rules on top of the models
| Rule | Effect |
|---|---|
| Active hazard (negation-aware) | urgency -> CRITICAL; electrical -> ELECTRICITY |
| Hazard resolved ("repaired") | never CRITICAL |
| Confidence < 50% | flagged for human review |

## 4. Transformer comparison (not used in the app)
| Model | Department macro-F1 | Urgency macro-F1 |
|---|---|---|
| TF-IDF + LR (ours) | 1.00 | 0.9965 |
| mBERT bert-base-multilingual-cased (fine-tuned, Colab) | 0.27 | 0.26 |

## 5. Hidden-test metrics (40-sample unseen mock test)
| Metric | Score |
|---|---|
| Department macro-F1 | 1.000 |
| Urgency accuracy | 0.875 (0.789 on the 19 clearly new complaints) |
| Entity-level micro-F1 (exact / partial) | 0.802 / 0.967 |
| CRITICAL-class recall (stress set) | 1.00 |
| Stress test | 44 / 45 |

## 6. Reproduce
    cd backend
    .venv/bin/python train.py --labels data/labels_all.csv
    .venv/bin/python evaluate.py --labels data/labels_all.csv
    .venv/bin/python predict.py --input mock/mock_hidden_input.csv --output mock/predictions.csv
    .venv/bin/python score.py --pred mock/predictions.csv --gold mock/mock_hidden_gold.csv

## 7. Limitations
- Trained on synthetic data; validation scores are optimistic. The mock hidden test is the honest estimate.
- Urgency is partly a judgement call (HIGH vs MEDIUM).
- Only 17 Bengaluru landmarks recognised.
- Development was assisted by an AI coding assistant (Claude); the deployed models are our own trained classifiers.
