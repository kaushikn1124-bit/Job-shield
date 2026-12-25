"""TF-IDF + Logistic Regression text classifier (label 1 = fake)."""
from pathlib import Path
import joblib
import pandas as pd
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import classification_report
from sklearn.model_selection import train_test_split
from sklearn.pipeline import make_pipeline

MODEL_PATH = Path(__file__).parent / "models" / "jobshield.joblib"


def train(csv_path="data/sample_jobs.csv"):
    df = pd.read_csv(csv_path).dropna(subset=["text", "label"])
    X_tr, X_te, y_tr, y_te = train_test_split(
        df.text, df.label, test_size=0.25, stratify=df.label, random_state=42)

    pipe = make_pipeline(
        TfidfVectorizer(ngram_range=(1, 2), stop_words="english", sublinear_tf=True),
        LogisticRegression(max_iter=1000, class_weight="balanced"),
    )
    pipe.fit(X_tr, y_tr)
    print(classification_report(y_te, pipe.predict(X_te), zero_division=0))

    pipe.fit(df.text, df.label)  # refit on everything
    MODEL_PATH.parent.mkdir(exist_ok=True)
    joblib.dump(pipe, MODEL_PATH)
    print(f"Saved model to {MODEL_PATH}")


def load():
    return joblib.load(MODEL_PATH) if MODEL_PATH.exists() else None


def fake_probability(model, text: str) -> float:
    return float(model.predict_proba([text])[0][1])


if __name__ == "__main__":
    import sys
    train(sys.argv[1] if len(sys.argv) > 1 else "data/sample_jobs.csv")
