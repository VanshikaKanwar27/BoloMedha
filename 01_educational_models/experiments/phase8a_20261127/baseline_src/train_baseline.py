from pathlib import Path

import joblib
import pandas as pd

from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import (
    accuracy_score,
    classification_report,
    confusion_matrix,
)
from sklearn.model_selection import train_test_split
from sklearn.pipeline import Pipeline


# ============================================================
# 1. FILE PATHS
# ============================================================

BASE_DIR = Path(__file__).resolve().parent.parent

DATA_PATH = BASE_DIR / "data" / "sample_questions.csv"
MODEL_PATH = BASE_DIR / "models" / "subject_classifier_baseline.joblib"
RESULTS_PATH = BASE_DIR / "results" / "baseline_results.txt"


# ============================================================
# 2. LOAD DATASET
# ============================================================

print("\nLoading educational dataset...")

df = pd.read_csv(DATA_PATH)

print(f"Total rows before cleaning: {len(df)}")


# ============================================================
# 3. VALIDATE DATASET
# ============================================================

required_columns = {"question", "subject"}

if not required_columns.issubset(df.columns):
    raise ValueError(
        "Dataset must contain 'question' and 'subject' columns."
    )


# ============================================================
# 4. CLEAN DATASET
# ============================================================

df = df.dropna(subset=["question", "subject"])
df = df.drop_duplicates()

print(f"Total rows after cleaning: {len(df)}")

print("\nClass distribution:")
print(df["subject"].value_counts())


# ============================================================
# 5. INPUT AND TARGET
# ============================================================

X = df["question"]
y = df["subject"]


# ============================================================
# 6. TRAIN / TEST SPLIT
# ============================================================

X_train, X_test, y_train, y_test = train_test_split(
    X,
    y,
    test_size=0.30,
    random_state=42,
    stratify=y,
)

print(f"\nTraining examples: {len(X_train)}")
print(f"Testing examples : {len(X_test)}")


# ============================================================
# 7. CREATE ML PIPELINE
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
                max_iter=1000,
            ),
        ),
    ]
)


# ============================================================
# 8. TRAIN MODEL
# ============================================================

print("\nTraining TF-IDF + Logistic Regression model...")

model.fit(X_train, y_train)

print("Training completed.")


# ============================================================
# 9. MAKE PREDICTIONS ON UNSEEN TEST DATA
# ============================================================

predictions = model.predict(X_test)


# ============================================================
# 10. EVALUATE MODEL
# ============================================================

accuracy = accuracy_score(y_test, predictions)

report = classification_report(
    y_test,
    predictions,
    zero_division=0,
)

labels = sorted(y.unique())

matrix = confusion_matrix(
    y_test,
    predictions,
    labels=labels,
)


print("\n======================================")
print("ROBOVAANI SUBJECT CLASSIFIER RESULTS")
print("======================================")

print(f"\nAccuracy: {accuracy:.4f}")

print("\nClassification Report:")
print(report)

print("Confusion Matrix:")
print("Labels:", labels)
print(matrix)


# ============================================================
# 11. SHOW TEST PREDICTIONS
# ============================================================

comparison = pd.DataFrame(
    {
        "Question": X_test.values,
        "Actual": y_test.values,
        "Predicted": predictions,
    }
)

print("\nTest Predictions:")
print(comparison.to_string(index=False))


# ============================================================
# 12. SAVE RESULTS
# ============================================================

RESULTS_PATH.parent.mkdir(parents=True, exist_ok=True)

with open(RESULTS_PATH, "w", encoding="utf-8") as file:

    file.write("RoboVaani Educational Subject Classifier\n")
    file.write("Baseline Model: TF-IDF + Logistic Regression\n\n")

    file.write(f"Dataset size: {len(df)}\n")
    file.write(f"Training examples: {len(X_train)}\n")
    file.write(f"Testing examples: {len(X_test)}\n")
    file.write(f"Accuracy: {accuracy:.4f}\n\n")

    file.write("Classification Report:\n")
    file.write(report)

    file.write("\nConfusion Matrix:\n")
    file.write(f"Labels: {labels}\n")
    file.write(str(matrix))

    file.write("\n\nTest Predictions:\n")
    file.write(comparison.to_string(index=False))


# ============================================================
# 13. SAVE TRAINED MODEL
# ============================================================

MODEL_PATH.parent.mkdir(parents=True, exist_ok=True)

joblib.dump(model, MODEL_PATH)


print("\nFiles created successfully.")

print("\nSaved trained model:")
print(MODEL_PATH)

print("\nSaved evaluation results:")
print(RESULTS_PATH)