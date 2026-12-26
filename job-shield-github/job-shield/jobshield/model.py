"""Text classifier: TF-IDF (unigrams + bigrams) + class-balanced Logistic Regression.

Label convention: 1 = fake / fraudulent posting, 0 = legitimate posting.
Run ``python -m jobshield.model [path/to/dataset.csv]`` to (re)train.
The CSV needs two columns: ``text`` and ``label``.
"""
from __future__ import annotations

import sys
from pathlib import Path

import joblib
import pandas as pd
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import classification_report
from sklearn.model_selection import train_test_split
from sklearn.pipeline import make_pipeline

ROOT = Path(__file__).resolve().parent.parent
DEFAULT_CSV = ROOT / "data" / "sample_jobs.csv"
MODEL_PATH = ROOT / "models" / "jobshield.joblib"


def build_pipeline():
    return make_pipeline(
        TfidfVectorizer(ngram_range=(1, 2), stop_words="english", sublinear_tf=True),
        LogisticRegression(max_iter=1000, class_weight="balanced"),
    )


def train(csv_path=DEFAULT_CSV, save=True, verbose=True):
    """Train on a CSV, report held-out metrics, refit on all data and save."""
    df = pd.read_csv(csv_path).dropna(subset=["text", "label"])
    df["label"] = df["label"].astype(int)
    x_tr, x_te, y_tr, y_te = train_test_split(
        df["text"], df["label"], test_size=0.25, stratify=df["label"], random_state=42)
    if verbose:
        print(classification_report(y_te, build_pipeline().fit(x_tr, y_tr).predict(x_te), zero_division=0))
    pipe = build_pipeline().fit(df["text"], df["label"])
    if save:
        MODEL_PATH.parent.mkdir(parents=True, exist_ok=True)
        joblib.dump(pipe, MODEL_PATH)
        if verbose:
            print(f"Saved model to {MODEL_PATH}")
    return pipe


def load(auto_train=True):
    """Load the saved model; retrain from the bundled CSV if it is missing or unreadable."""
    if MODEL_PATH.exists():
        try:
            return joblib.load(MODEL_PATH)
        except Exception:  # e.g. saved with a different scikit-learn version
            pass
    if auto_train and DEFAULT_CSV.exists():
        return train(verbose=False)
    return None


def fake_probability(model, text: str) -> float:
    return float(model.predict_proba([text])[0][1])


if __name__ == "__main__":
    train(sys.argv[1] if len(sys.argv) > 1 else DEFAULT_CSV)
