from pathlib import Path

import joblib
import pandas as pd

from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.neural_network import MLPClassifier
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

print("\nTraining TF-IDF + MLP neural network...")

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
        MLPClassifier(
            hidden_layer_sizes=(128, 64),
            activation="relu",
            solver="adam",
            max_iter=500,
            random_state=42,
            early_stopping=True,
            validation_fraction=0.15,
            n_iter_no_change=20,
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
# RESULTS
# ============================================================

print("\n======================================")
print("JEE DIFFICULTY MLP")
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
    / "jee_difficulty_mlp.joblib"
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
    / "jee_difficulty_mlp_validation.txt"
)

with open(
    RESULT_PATH,
    "w",
    encoding="utf-8",
) as file:

    file.write(
        "JEE DIFFICULTY MLP\n"
    )

    file.write(
        "TF-IDF + MLP Neural Network\n\n"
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