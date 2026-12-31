from pathlib import Path

import joblib
import pandas as pd

from sklearn.metrics import (
    accuracy_score,
    classification_report,
    confusion_matrix,
    f1_score,
)


# ============================================================
# PATHS
# ============================================================

BASE_DIR = Path(__file__).resolve().parent.parent

TEST_PATH = (
    BASE_DIR
    / "data"
    / "jee"
    / "difficulty_splits"
    / "test.csv"
)

MODEL_PATH = (
    BASE_DIR
    / "models"
    / "jee_difficulty_balanced.joblib"
)

RESULT_PATH = (
    BASE_DIR
    / "results"
    / "jee_difficulty_final_test_results.txt"
)

PREDICTIONS_PATH = (
    BASE_DIR
    / "results"
    / "jee_difficulty_test_predictions.csv"
)


# ============================================================
# LOAD FINAL SELECTED MODEL
# ============================================================

print("Loading selected model...")

model = joblib.load(MODEL_PATH)

print(
    "Selected model: "
    "TF-IDF + Balanced Logistic Regression"
)


# ============================================================
# LOAD LOCKED TEST SET
# ============================================================

print("\nLoading FINAL TEST SET...")

test_df = pd.read_csv(TEST_PATH)

print(f"Test examples: {len(test_df)}")

X_test = test_df["question"].fillna("")
y_test = test_df["difficulty"]


# ============================================================
# PREDICT
# ============================================================

print("\nRunning one-time final test evaluation...")

predictions = model.predict(X_test)

labels = [
    "Easy",
    "Moderate",
    "Tough",
]


# ============================================================
# METRIC FUNCTION
# ============================================================

def calculate_metrics(
    true_labels,
    predicted_labels,
):

    accuracy = accuracy_score(
        true_labels,
        predicted_labels,
    )

    macro_f1 = f1_score(
        true_labels,
        predicted_labels,
        average="macro",
    )

    weighted_f1 = f1_score(
        true_labels,
        predicted_labels,
        average="weighted",
    )

    report = classification_report(
        true_labels,
        predicted_labels,
        labels=labels,
        digits=4,
        zero_division=0,
    )

    matrix = confusion_matrix(
        true_labels,
        predicted_labels,
        labels=labels,
    )

    return (
        accuracy,
        macro_f1,
        weighted_f1,
        report,
        matrix,
    )


# ============================================================
# OVERALL TEST METRICS
# ============================================================

(
    accuracy,
    macro_f1,
    weighted_f1,
    report,
    matrix,
) = calculate_metrics(
    y_test,
    predictions,
)


print("\n======================================")
print("FINAL HELD-OUT TEST RESULTS")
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
# IMAGE MARKER ANALYSIS
# ============================================================

image_mask = (
    test_df["question"]
    .fillna("")
    .str.contains(
        r"\[IMAGE\]",
        case=False,
        regex=True,
    )
)

text_mask = ~image_mask


print("\n======================================")
print("IMAGE MARKER ANALYSIS")
print("======================================")

print(
    f"\nQuestions containing [IMAGE]: "
    f"{image_mask.sum()}"
)

print(
    f"Questions without [IMAGE]: "
    f"{text_mask.sum()}"
)


# ============================================================
# SUBGROUP FUNCTION
# ============================================================

def print_subgroup(
    name,
    mask,
):

    if mask.sum() == 0:
        print(
            f"\n{name}: No examples."
        )
        return

    true_subset = y_test[mask]

    predicted_subset = (
        predictions[mask.to_numpy()]
    )

    (
        subset_accuracy,
        subset_macro_f1,
        subset_weighted_f1,
        _,
        _,
    ) = calculate_metrics(
        true_subset,
        predicted_subset,
    )

    print(f"\n{name}")

    print(
        f"Examples    : "
        f"{mask.sum()}"
    )

    print(
        f"Accuracy    : "
        f"{subset_accuracy:.4f}"
    )

    print(
        f"Macro F1    : "
        f"{subset_macro_f1:.4f}"
    )

    print(
        f"Weighted F1 : "
        f"{subset_weighted_f1:.4f}"
    )


print_subgroup(
    "WITHOUT [IMAGE]",
    text_mask,
)

print_subgroup(
    "WITH [IMAGE]",
    image_mask,
)


# ============================================================
# SAVE PREDICTIONS
# ============================================================

output_df = test_df.copy()

output_df[
    "predicted_difficulty"
] = predictions

output_df[
    "correct_prediction"
] = (
    output_df["difficulty"]
    == output_df["predicted_difficulty"]
)

output_df[
    "contains_image_marker"
] = image_mask

output_df.to_csv(
    PREDICTIONS_PATH,
    index=False,
)


# ============================================================
# SAVE RESULTS
# ============================================================

with open(
    RESULT_PATH,
    "w",
    encoding="utf-8",
) as file:

    file.write(
        "JEE DIFFICULTY FINAL TEST\n"
    )

    file.write(
        "Selected model: "
        "TF-IDF + Balanced Logistic Regression\n\n"
    )

    file.write(
        f"Test examples: "
        f"{len(test_df)}\n\n"
    )

    file.write(
        f"Accuracy: "
        f"{accuracy:.4f}\n"
    )

    file.write(
        f"Macro F1: "
        f"{macro_f1:.4f}\n"
    )

    file.write(
        f"Weighted F1: "
        f"{weighted_f1:.4f}\n\n"
    )

    file.write(
        "Classification Report:\n"
    )

    file.write(report)

    file.write(
        "\nConfusion Matrix:\n"
    )

    file.write(str(matrix))

    file.write(
        "\n\nIMAGE MARKER COUNTS\n"
    )

    file.write(
        f"With [IMAGE]: "
        f"{image_mask.sum()}\n"
    )

    file.write(
        f"Without [IMAGE]: "
        f"{text_mask.sum()}\n"
    )


print("\nPredictions saved to:")
print(PREDICTIONS_PATH)

print("\nFinal test results saved to:")
print(RESULT_PATH)