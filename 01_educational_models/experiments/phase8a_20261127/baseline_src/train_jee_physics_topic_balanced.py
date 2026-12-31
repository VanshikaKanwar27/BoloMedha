
from pathlib import Path

import joblib
import pandas as pd

from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.pipeline import Pipeline
from sklearn.metrics import (
    accuracy_score,
    f1_score,
    classification_report,
    confusion_matrix,
)

BASE_DIR = Path(__file__).resolve().parent.parent

DATA_DIR = (
    BASE_DIR / "data" / "jee" / "topic"
    / "clean" / "splits" / "physics"
)

MODEL_DIR = BASE_DIR / "models"
RESULT_DIR = BASE_DIR / "results"

MODEL_DIR.mkdir(parents=True, exist_ok=True)
RESULT_DIR.mkdir(parents=True, exist_ok=True)

train = pd.read_csv(DATA_DIR / "train.csv")
val = pd.read_csv(DATA_DIR / "validation.csv")

X_train = train["question"].fillna("").astype(str)
y_train = train["topic"]

X_val = val["question"].fillna("").astype(str)
y_val = val["topic"]

print("PHYSICS TOPIC EXPERIMENT 2")
print("TF-IDF + BALANCED LOGISTIC REGRESSION")
print("Train:", len(train))
print("Validation:", len(val))
print("Classes:", y_train.nunique())

model = Pipeline([
    (
        "tfidf",
        TfidfVectorizer(
            ngram_range=(1, 2),
            min_df=2,
            max_features=20000,
            sublinear_tf=True,
        ),
    ),
    (
        "classifier",
        LogisticRegression(
            max_iter=2000,
            random_state=42,
            class_weight="balanced",
        ),
    ),
])

print("\nTraining balanced model...")
model.fit(X_train, y_train)

predictions = model.predict(X_val)

accuracy = accuracy_score(y_val, predictions)
macro_f1 = f1_score(
    y_val, predictions, average="macro"
)
weighted_f1 = f1_score(
    y_val, predictions, average="weighted"
)

labels = sorted(y_train.unique())

report = classification_report(
    y_val,
    predictions,
    labels=labels,
    zero_division=0,
)

matrix = confusion_matrix(
    y_val,
    predictions,
    labels=labels,
)

output = (
    "PHYSICS TOPIC EXPERIMENT 2\n"
    "TF-IDF + Balanced Logistic Regression\n\n"
    f"Training examples: {len(train)}\n"
    f"Validation examples: {len(val)}\n"
    f"Classes: {len(labels)}\n\n"
    f"Validation Accuracy: {accuracy:.4f}\n"
    f"Validation Macro F1: {macro_f1:.4f}\n"
    f"Validation Weighted F1: {weighted_f1:.4f}\n\n"
    f"Classification Report:\n{report}\n"
    f"Confusion Matrix:\n{matrix}\n"
    f"Label order:\n{labels}\n"
)

print("\n" + output)

model_path = (
    MODEL_DIR / "jee_physics_topic_balanced.joblib"
)
result_path = (
    RESULT_DIR / "jee_physics_topic_balanced.txt"
)

joblib.dump(model, model_path)
result_path.write_text(output, encoding="utf-8")

print("Model saved:", model_path)
print("Results saved:", result_path)
