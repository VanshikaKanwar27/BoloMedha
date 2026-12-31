
from pathlib import Path
import pandas as pd
import joblib

from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.pipeline import Pipeline
from sklearn.metrics import (
    accuracy_score,
    f1_score,
    classification_report,
)

BASE = Path(__file__).resolve().parent.parent

DATA = (
    BASE / "data" / "jee" / "topic"
    / "clean" / "splits" / "mathematics"
)

MODELS = BASE / "models"
RESULTS = BASE / "results"

MODELS.mkdir(parents=True, exist_ok=True)
RESULTS.mkdir(parents=True, exist_ok=True)

train = pd.read_csv(DATA / "train.csv")
val = pd.read_csv(DATA / "validation.csv")

print("JEE MATHEMATICS TOPIC EXPERIMENT 1")
print("Training:", len(train))
print("Validation:", len(val))
print("Classes:", train["topic"].nunique())

model = Pipeline([
    (
        "tfidf",
        TfidfVectorizer(
            ngram_range=(1, 2),
            max_features=10000,
            sublinear_tf=True,
        ),
    ),
    (
        "classifier",
        LogisticRegression(
            max_iter=2000,
            random_state=42,
        ),
    ),
])

model.fit(
    train["question"].fillna(""),
    train["topic"],
)

predictions = model.predict(
    val["question"].fillna("")
)

accuracy = accuracy_score(
    val["topic"], predictions
)

macro_f1 = f1_score(
    val["topic"],
    predictions,
    average="macro",
    zero_division=0,
)

weighted_f1 = f1_score(
    val["topic"],
    predictions,
    average="weighted",
    zero_division=0,
)

report = classification_report(
    val["topic"],
    predictions,
    zero_division=0,
)

print("\nFINAL VALIDATION METRICS")
print("Accuracy:", round(accuracy, 4))
print("Macro F1:", round(macro_f1, 4))
print("Weighted F1:", round(weighted_f1, 4))

print("\nCLASSIFICATION REPORT")
print(report)

model_path = MODELS / "jee_math_topic_baseline.joblib"
joblib.dump(model, model_path)

result_path = RESULTS / "jee_math_topic_baseline.txt"

with open(result_path, "w", encoding="utf-8") as f:
    f.write("JEE MATHEMATICS TOPIC EXPERIMENT 1\n")
    f.write(f"Training: {len(train)}\n")
    f.write(f"Validation: {len(val)}\n")
    f.write(f"Classes: {train['topic'].nunique()}\n")
    f.write(f"Accuracy: {accuracy:.4f}\n")
    f.write(f"Macro F1: {macro_f1:.4f}\n")
    f.write(f"Weighted F1: {weighted_f1:.4f}\n\n")
    f.write(report)

print("\nModel saved:", model_path)
print("Results saved:", result_path)
