from pathlib import Path

import pandas as pd
import torch

from sklearn.metrics import (
    accuracy_score,
    classification_report,
    confusion_matrix,
    f1_score,
)

from torch.utils.data import DataLoader, Dataset
from transformers import (
    AutoModelForSequenceClassification,
    AutoTokenizer,
)


# ============================================================
# 1. PATHS
# ============================================================

BASE_DIR = Path(__file__).resolve().parent.parent

TEST_PATH = (
    BASE_DIR
    / "data"
    / "mmlu"
    / "classifier_splits"
    / "test.csv"
)

MODEL_DIR = (
    BASE_DIR
    / "models"
    / "mmlu_distilbert"
)

RESULTS_PATH = (
    BASE_DIR
    / "results"
    / "mmlu_distilbert_final_test_results.txt"
)

PREDICTIONS_PATH = (
    BASE_DIR
    / "results"
    / "mmlu_distilbert_test_predictions.csv"
)

MAX_LENGTH = 128
BATCH_SIZE = 8


# ============================================================
# 2. LOAD TEST DATA
# ============================================================

print("\nLoading FINAL test dataset...")

test_df = pd.read_csv(TEST_PATH)

print(f"Test examples: {len(test_df)}")


# ============================================================
# 3. LOAD SAVED MODEL + TOKENIZER
# ============================================================

print("\nLoading selected DistilBERT model...")

tokenizer = AutoTokenizer.from_pretrained(
    MODEL_DIR
)

model = AutoModelForSequenceClassification.from_pretrained(
    MODEL_DIR
)

device = torch.device("cpu")
model.to(device)
model.eval()

print("Model loaded.")
print(f"Device: {device}")


# ============================================================
# 4. LABEL MAPPING
# ============================================================

id_to_label = {
    int(key): value
    for key, value in model.config.id2label.items()
}

label_to_id = {
    value: key
    for key, value in id_to_label.items()
}

labels = [
    id_to_label[index]
    for index in sorted(id_to_label)
]

print("\nLabels:")

for index, label in id_to_label.items():
    print(f"{index}: {label}")


# ============================================================
# 5. TEST DATASET
# ============================================================

class TestQuestionDataset(Dataset):

    def __init__(self, dataframe):
        self.questions = dataframe["question"].tolist()

        self.labels = [
            label_to_id[label]
            for label in dataframe["subject"]
        ]

    def __len__(self):
        return len(self.questions)

    def __getitem__(self, index):

        encoding = tokenizer(
            self.questions[index],
            truncation=True,
            padding="max_length",
            max_length=MAX_LENGTH,
            return_tensors="pt",
        )

        return {
            "input_ids":
                encoding["input_ids"].squeeze(0),

            "attention_mask":
                encoding["attention_mask"].squeeze(0),

            "labels":
                torch.tensor(
                    self.labels[index],
                    dtype=torch.long,
                ),
        }


test_dataset = TestQuestionDataset(test_df)

test_loader = DataLoader(
    test_dataset,
    batch_size=BATCH_SIZE,
    shuffle=False,
)


# ============================================================
# 6. FINAL TEST INFERENCE
# ============================================================

print("\nRunning FINAL test evaluation...")

true_ids = []
predicted_ids = []

with torch.no_grad():

    for batch in test_loader:

        input_ids = batch[
            "input_ids"
        ].to(device)

        attention_mask = batch[
            "attention_mask"
        ].to(device)

        batch_labels = batch[
            "labels"
        ].to(device)

        outputs = model(
            input_ids=input_ids,
            attention_mask=attention_mask,
        )

        predictions = torch.argmax(
            outputs.logits,
            dim=1,
        )

        true_ids.extend(
            batch_labels.cpu().numpy()
        )

        predicted_ids.extend(
            predictions.cpu().numpy()
        )


# ============================================================
# 7. CONVERT IDS TO SUBJECT NAMES
# ============================================================

true_subjects = [
    id_to_label[int(index)]
    for index in true_ids
]

predicted_subjects = [
    id_to_label[int(index)]
    for index in predicted_ids
]


# ============================================================
# 8. FINAL METRICS
# ============================================================

accuracy = accuracy_score(
    true_subjects,
    predicted_subjects,
)

macro_f1 = f1_score(
    true_subjects,
    predicted_subjects,
    average="macro",
)

weighted_f1 = f1_score(
    true_subjects,
    predicted_subjects,
    average="weighted",
)

report = classification_report(
    true_subjects,
    predicted_subjects,
    zero_division=0,
)

matrix = confusion_matrix(
    true_subjects,
    predicted_subjects,
    labels=labels,
)


# ============================================================
# 9. PRINT RESULTS
# ============================================================

print("\n======================================")
print("DISTILBERT FINAL TEST RESULTS")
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
# 10. SAVE INDIVIDUAL PREDICTIONS
# ============================================================

predictions_df = test_df.copy()

predictions_df["predicted_subject"] = (
    predicted_subjects
)

predictions_df["correct"] = (
    predictions_df["subject"]
    == predictions_df["predicted_subject"]
)

PREDICTIONS_PATH.parent.mkdir(
    parents=True,
    exist_ok=True,
)

predictions_df.to_csv(
    PREDICTIONS_PATH,
    index=False,
)


# ============================================================
# 11. SAVE FINAL RESULTS
# ============================================================

with open(
    RESULTS_PATH,
    "w",
    encoding="utf-8",
) as file:

    file.write(
        "RoboVaani MMLU Subject Classifier\n"
    )

    file.write(
        "FINAL HELD-OUT TEST EVALUATION\n\n"
    )

    file.write(
        "Selected model: Fine-tuned DistilBERT\n"
    )

    file.write(
        f"Test examples: {len(test_df)}\n\n"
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


print("\nFinal test results saved to:")
print(RESULTS_PATH)

print("\nIndividual predictions saved to:")
print(PREDICTIONS_PATH)