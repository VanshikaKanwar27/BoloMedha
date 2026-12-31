from pathlib import Path

import joblib
import pandas as pd

from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import (
    accuracy_score,
    classification_report,
    confusion_matrix,
    f1_score,
)
from sklearn.pipeline import Pipeline


# ============================================================
# PATHS
# ============================================================

BASE_DIR = Path(__file__).resolve().parent.parent

DATA_DIR = (
    BASE_DIR
    / "data"
    / "jee"
    / "difficulty_splits"
)

MODEL_DIR = BASE_DIR / "models"
RESULTS_DIR = BASE_DIR / "results"

MODEL_DIR.mkdir(exist_ok=True)
RESULTS_DIR.mkdir(exist_ok=True)

TRAIN_PATH = DATA_DIR / "train_final.csv"
VALIDATION_PATH = DATA_DIR / "validation.csv"


# ============================================================
# LOAD DATA
# ============================================================

print("Loading JEE difficulty dataset...")

train_df = pd.read_csv(TRAIN_PATH)
validation_df = pd.read_csv(VALIDATION_PATH)

print(f"Training examples: {len(train_df)}")
print(f"Validation examples: {len(validation_df)}")


X_train = train_df["question"].fillna("")
y_train = train_df["difficulty"]

X_validation = validation_df["question"].fillna("")
y_validation = validation_df["difficulty"]


# ============================================================
# MODEL
# ============================================================

print("\nTraining TF-IDF + Logistic Regression baseline...")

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


model.fit(
    X_train,
    y_train
)


# ============================================================
# VALIDATION
# ============================================================

print("\nRunning validation...")

predictions = model.predict(
    X_validation
)

accuracy = accuracy_score(
    y_validation,
    predictions
)

macro_f1 = f1_score(
    y_validation,
    predictions,
    average="macro",
)

weighted_f1 = f1_score(
    y_validation,
    predictions,
    average="weighted",
)

labels = [
    "Easy",
    "Moderate",
    "Tough",
]

report = classification_report(
    y_validation,
    predictions,
    labels=labels,
    digits=4,
)

matrix = confusion_matrix(
    y_validation,
    predictions,
    labels=labels,
)


# ============================================================
# DISPLAY RESULTS
# ============================================================

print("\n======================================")
print("JEE DIFFICULTY BALANCED")
print("VALIDATION RESULTS")
print("======================================")

print(f"\nAccuracy    : {accuracy:.4f}")
print(f"Macro F1    : {macro_f1:.4f}")
print(f"Weighted F1 : {weighted_f1:.4f}")

print("\nClassification Report:")
print(report)

print("Confusion Matrix:")
print("Labels:", labels)
print(matrix)


# ============================================================
# SAVE MODEL
# ============================================================

MODEL_PATH = (
    MODEL_DIR
    / "jee_difficulty_balanced.joblib"
)

joblib.dump(
    model,
    MODEL_PATH
)


# ============================================================
# SAVE RESULTS
# ============================================================

RESULT_PATH = (
    RESULTS_DIR
    / "jee_difficulty_balanced_validation.txt"
)

with open(
    RESULT_PATH,
    "w",
    encoding="utf-8",
) as file:

    file.write(
        "JEE DIFFICULTY BALANCED\n"
    )

    file.write(
        "TF-IDF + Logistic Regression\n\n"
    )

    file.write(
        f"Accuracy: {accuracy:.4f}\n"
    )

    file.write(
        f"Macro F1: {macro_f1:.4f}\n"
    )

    file.write(
        f"Weighted F1: {weighted_f1:.4f}\n\n"
    )

    file.write(
        "Classification Report:\n"
    )

    file.write(report)

    file.write(
        "\nConfusion Matrix:\n"
    )

    file.write(str(matrix))


print("\nModel saved to:")
print(MODEL_PATH)

print("\nValidation results saved to:")
print(RESULT_PATH)