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
# 1. PATHS
# ============================================================

BASE_DIR = Path(__file__).resolve().parent.parent

DATA_DIR = (
    BASE_DIR
    / "data"
    / "mmlu"
    / "classifier_splits"
)

TRAIN_PATH = DATA_DIR / "train.csv"
VALIDATION_PATH = DATA_DIR / "validation.csv"

MODEL_PATH = (
    BASE_DIR
    / "models"
    / "mmlu_subject_classifier_balanced.joblib"
)

RESULTS_PATH = (
    BASE_DIR
    / "results"
    / "mmlu_balanced_validation_results.txt"
)


# ============================================================
# 2. LOAD TRAINING AND VALIDATION DATA
# ============================================================

print("\nLoading classifier datasets...")

train_df = pd.read_csv(TRAIN_PATH)
validation_df = pd.read_csv(VALIDATION_PATH)

print(f"Training examples   : {len(train_df)}")
print(f"Validation examples : {len(validation_df)}")


# ============================================================
# 3. DEFINE INPUTS AND LABELS
# ============================================================

X_train = train_df["question"]
y_train = train_df["subject"]

X_validation = validation_df["question"]
y_validation = validation_df["subject"]


# ============================================================
# 4. CREATE BALANCED PIPELINE
# ============================================================

model = Pipeline(
    [
        (
            "tfidf",
            TfidfVectorizer(
                lowercase=True,
                ngram_range=(1, 2),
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
    ]
)


# ============================================================
# 5. TRAIN MODEL
# ============================================================

print("\nTraining balanced real-data model...")

model.fit(
    X_train,
    y_train,
)

print("Training completed.")


# ============================================================
# 6. VALIDATION PREDICTIONS
# ============================================================

predictions = model.predict(X_validation)


# ============================================================
# 7. EVALUATION
# ============================================================

accuracy = accuracy_score(
    y_validation,
    predictions,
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

report = classification_report(
    y_validation,
    predictions,
    zero_division=0,
)

labels = sorted(y_train.unique())

matrix = confusion_matrix(
    y_validation,
    predictions,
    labels=labels,
)


# ============================================================
# 8. PRINT RESULTS
# ============================================================

print("\n======================================")
print("MMLU BALANCED LOGISTIC REGRESSION")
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
# 9. SHOW VALIDATION PREDICTIONS
# ============================================================

comparison = pd.DataFrame(
    {
        "Question": X_validation.values,
        "Actual": y_validation.values,
        "Predicted": predictions,
    }
)

comparison["Correct"] = (
    comparison["Actual"]
    == comparison["Predicted"]
)

print("\nFirst 20 validation predictions:")
print(
    comparison.head(20).to_string(index=False)
)


# ============================================================
# 10. SAVE RESULTS
# ============================================================

RESULTS_PATH.parent.mkdir(
    parents=True,
    exist_ok=True,
)

with open(
    RESULTS_PATH,
    "w",
    encoding="utf-8",
) as file:

    file.write(
        "RoboVaani MMLU Subject Classifier\n"
    )

    file.write(
        "Experiment 2: TF-IDF + Balanced Logistic Regression\n\n"
    )

    file.write(
        f"Training examples: {len(train_df)}\n"
    )

    file.write(
        f"Validation examples: {len(validation_df)}\n\n"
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

    file.write(
        f"Labels: {labels}\n"
    )

    file.write(str(matrix))

    file.write(
        "\n\nValidation Predictions:\n"
    )

    file.write(
        comparison.to_string(index=False)
    )


# ============================================================
# 11. SAVE MODEL
# ============================================================

MODEL_PATH.parent.mkdir(
    parents=True,
    exist_ok=True,
)

joblib.dump(
    model,
    MODEL_PATH,
)


print("\nModel saved to:")
print(MODEL_PATH)

print("\nValidation results saved to:")
print(RESULTS_PATH)