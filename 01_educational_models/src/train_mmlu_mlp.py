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
    / "mmlu_subject_classifier_mlp.joblib"
)

RESULTS_PATH = (
    BASE_DIR
    / "results"
    / "mmlu_mlp_validation_results.txt"
)


# ============================================================
# 2. LOAD DATA
# ============================================================

print("\nLoading classifier datasets...")

train_df = pd.read_csv(TRAIN_PATH)
validation_df = pd.read_csv(VALIDATION_PATH)

print(f"Training examples   : {len(train_df)}")
print(f"Validation examples : {len(validation_df)}")


# ============================================================
# 3. INPUTS AND LABELS
# ============================================================

X_train = train_df["question"]
y_train = train_df["subject"]

X_validation = validation_df["question"]
y_validation = validation_df["subject"]


# ============================================================
# 4. CREATE NEURAL NETWORK PIPELINE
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
    ]
)


# ============================================================
# 5. TRAIN
# ============================================================

print("\nTraining MLP neural network...")
print("This may take longer than Logistic Regression.")

model.fit(
    X_train,
    y_train,
)

print("Training completed.")

mlp = model.named_steps["classifier"]

print(f"Training iterations : {mlp.n_iter_}")
print(f"Final training loss : {mlp.loss_:.4f}")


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
print("MMLU MLP NEURAL NETWORK")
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
# 9. SAVE RESULTS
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
        "Experiment 3: TF-IDF + MLP Neural Network\n\n"
    )

    file.write(
        f"Training examples: {len(train_df)}\n"
    )

    file.write(
        f"Validation examples: {len(validation_df)}\n"
    )

    file.write(
        f"Training iterations: {mlp.n_iter_}\n"
    )

    file.write(
        f"Final training loss: {mlp.loss_:.4f}\n\n"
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


# ============================================================
# 10. SAVE MODEL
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