from pathlib import Path
import json
import time

import numpy as np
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
# 1. CONFIGURATION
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

MODEL_DIR = (
    BASE_DIR
    / "models"
    / "mmlu_distilbert"
)

RESULTS_PATH = (
    BASE_DIR
    / "results"
    / "mmlu_distilbert_validation_results.txt"
)

MODEL_NAME = "distilbert/distilbert-base-uncased"

MAX_LENGTH = 128
BATCH_SIZE = 8
EPOCHS = 3
LEARNING_RATE = 2e-5
RANDOM_SEED = 42


# ============================================================
# 2. REPRODUCIBILITY
# ============================================================

torch.manual_seed(RANDOM_SEED)
np.random.seed(RANDOM_SEED)


# ============================================================
# 3. LOAD DATA
# ============================================================

print("\nLoading classifier datasets...")

train_df = pd.read_csv(TRAIN_PATH)
validation_df = pd.read_csv(VALIDATION_PATH)

print(f"Training examples   : {len(train_df)}")
print(f"Validation examples : {len(validation_df)}")


# ============================================================
# 4. LABEL MAPPING
# ============================================================

labels = sorted(train_df["subject"].unique())

label_to_id = {
    label: index
    for index, label in enumerate(labels)
}

id_to_label = {
    index: label
    for label, index in label_to_id.items()
}

print("\nLabel mapping:")

for label, index in label_to_id.items():
    print(f"{index}: {label}")


# ============================================================
# 5. LOAD TOKENIZER
# ============================================================

print("\nLoading DistilBERT tokenizer...")

tokenizer = AutoTokenizer.from_pretrained(
    MODEL_NAME
)


# ============================================================
# 6. DATASET CLASS
# ============================================================

class QuestionDataset(Dataset):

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

        item = {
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

        return item


# ============================================================
# 7. DATA LOADERS
# ============================================================

train_dataset = QuestionDataset(train_df)

validation_dataset = QuestionDataset(
    validation_df
)

train_loader = DataLoader(
    train_dataset,
    batch_size=BATCH_SIZE,
    shuffle=True,
)

validation_loader = DataLoader(
    validation_dataset,
    batch_size=BATCH_SIZE,
    shuffle=False,
)


# ============================================================
# 8. LOAD MODEL
# ============================================================

print("\nLoading DistilBERT classification model...")

model = AutoModelForSequenceClassification.from_pretrained(
    MODEL_NAME,
    num_labels=len(labels),
    id2label=id_to_label,
    label2id=label_to_id,
)

device = torch.device("cpu")

model.to(device)

print(f"Training device: {device}")


# ============================================================
# 9. OPTIMIZER
# ============================================================

optimizer = torch.optim.AdamW(
    model.parameters(),
    lr=LEARNING_RATE,
)


# ============================================================
# 10. TRAINING
# ============================================================

print("\n======================================")
print("DISTILBERT FINE-TUNING")
print("======================================")

training_start = time.time()

for epoch in range(EPOCHS):

    model.train()

    total_loss = 0.0

    print(
        f"\nEpoch {epoch + 1}/{EPOCHS}"
    )

    for batch_number, batch in enumerate(
        train_loader,
        start=1,
    ):

        optimizer.zero_grad()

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
            labels=batch_labels,
        )

        loss = outputs.loss

        loss.backward()

        optimizer.step()

        total_loss += loss.item()

        if batch_number % 20 == 0:
            print(
                f"  Batch "
                f"{batch_number}/"
                f"{len(train_loader)}"
                f" | Loss: "
                f"{loss.item():.4f}"
            )

    average_loss = (
        total_loss
        / len(train_loader)
    )

    print(
        f"Epoch {epoch + 1} "
        f"average loss: "
        f"{average_loss:.4f}"
    )


training_seconds = (
    time.time()
    - training_start
)

print(
    f"\nTraining time: "
    f"{training_seconds / 60:.2f} minutes"
)


# ============================================================
# 11. VALIDATION
# ============================================================

print("\nRunning validation...")

model.eval()

true_labels = []
predicted_labels = []

with torch.no_grad():

    for batch in validation_loader:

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

        true_labels.extend(
            batch_labels.cpu().numpy()
        )

        predicted_labels.extend(
            predictions.cpu().numpy()
        )


# ============================================================
# 12. CONVERT IDS BACK TO SUBJECTS
# ============================================================

true_subjects = [
    id_to_label[int(label)]
    for label in true_labels
]

predicted_subjects = [
    id_to_label[int(label)]
    for label in predicted_labels
]


# ============================================================
# 13. METRICS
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
# 14. PRINT RESULTS
# ============================================================

print("\n======================================")
print("MMLU DISTILBERT")
print("VALIDATION RESULTS")
print("======================================")

print(
    f"\nAccuracy    : "
    f"{accuracy:.4f}"
)

print(
    f"Macro F1    : "
    f"{macro_f1:.4f}"
)

print(
    f"Weighted F1 : "
    f"{weighted_f1:.4f}"
)

print("\nClassification Report:")
print(report)

print("Confusion Matrix:")
print("Labels:", labels)
print(matrix)


# ============================================================
# 15. SAVE MODEL + TOKENIZER
# ============================================================

MODEL_DIR.mkdir(
    parents=True,
    exist_ok=True,
)

model.save_pretrained(
    MODEL_DIR
)

tokenizer.save_pretrained(
    MODEL_DIR
)

with open(
    MODEL_DIR / "label_mapping.json",
    "w",
    encoding="utf-8",
) as file:

    json.dump(
        label_to_id,
        file,
        indent=4,
    )


# ============================================================
# 16. SAVE RESULTS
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
        "Experiment 4: "
        "Fine-tuned DistilBERT\n\n"
    )

    file.write(
        f"Model: {MODEL_NAME}\n"
    )

    file.write(
        f"Training examples: "
        f"{len(train_df)}\n"
    )

    file.write(
        f"Validation examples: "
        f"{len(validation_df)}\n"
    )

    file.write(
        f"Epochs: {EPOCHS}\n"
    )

    file.write(
        f"Batch size: {BATCH_SIZE}\n"
    )

    file.write(
        f"Learning rate: "
        f"{LEARNING_RATE}\n"
    )

    file.write(
        f"Max token length: "
        f"{MAX_LENGTH}\n"
    )

    file.write(
        f"Training time minutes: "
        f"{training_seconds / 60:.2f}\n\n"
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

    file.write(
        f"Labels: {labels}\n"
    )

    file.write(str(matrix))


print("\nModel saved to:")
print(MODEL_DIR)

print("\nValidation results saved to:")
print(RESULTS_PATH)