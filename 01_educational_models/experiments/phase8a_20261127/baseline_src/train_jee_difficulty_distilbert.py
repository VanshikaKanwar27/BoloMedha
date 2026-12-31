from pathlib import Path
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

from transformers import (
    AutoModelForSequenceClassification,
    AutoTokenizer,
)


# ============================================================
# CONFIGURATION
# ============================================================

BASE_DIR = Path(__file__).resolve().parent.parent

DATA_DIR = (
    BASE_DIR
    / "data"
    / "jee"
    / "difficulty_splits"
)

MODEL_DIR = (
    BASE_DIR
    / "models"
    / "jee_difficulty_distilbert"
)

RESULTS_DIR = BASE_DIR / "results"

MODEL_DIR.mkdir(
    parents=True,
    exist_ok=True
)

RESULTS_DIR.mkdir(
    parents=True,
    exist_ok=True
)

TRAIN_PATH = DATA_DIR / "train_final.csv"
VALIDATION_PATH = DATA_DIR / "validation.csv"

MODEL_NAME = "distilbert/distilbert-base-uncased"

MAX_LENGTH = 128
BATCH_SIZE = 8
EPOCHS = 3
LEARNING_RATE = 2e-5
SEED = 42


# ============================================================
# REPRODUCIBILITY
# ============================================================

torch.manual_seed(SEED)
np.random.seed(SEED)

if torch.cuda.is_available():
    torch.cuda.manual_seed_all(SEED)


# ============================================================
# LOAD DATA
# ============================================================

print("Loading JEE difficulty dataset...")

train_df = pd.read_csv(TRAIN_PATH)
validation_df = pd.read_csv(VALIDATION_PATH)

print(f"Training examples: {len(train_df)}")
print(f"Validation examples: {len(validation_df)}")


# ============================================================
# LABELS
# ============================================================

labels = [
    "Easy",
    "Moderate",
    "Tough",
]

label2id = {
    label: index
    for index, label in enumerate(labels)
}

id2label = {
    index: label
    for label, index in label2id.items()
}

print("\nLabels:")

for index, label in id2label.items():
    print(f"{index}: {label}")


# ============================================================
# CLASS WEIGHTS
# ============================================================

class_counts = (
    train_df["difficulty"]
    .value_counts()
)

total_samples = len(train_df)
num_classes = len(labels)

class_weights = []

for label in labels:

    count = class_counts[label]

    weight = (
        total_samples
        / (num_classes * count)
    )

    class_weights.append(weight)


print("\nClass counts:")

for label in labels:
    print(
        f"{label}: "
        f"{class_counts[label]}"
    )


print("\nClass weights:")

for label, weight in zip(
    labels,
    class_weights,
):
    print(
        f"{label}: "
        f"{weight:.4f}"
    )


# ============================================================
# TOKENIZER
# ============================================================

print("\nLoading tokenizer...")

tokenizer = AutoTokenizer.from_pretrained(
    MODEL_NAME
)


def tokenize_texts(texts):

    return tokenizer(
        texts.tolist(),
        padding=True,
        truncation=True,
        max_length=MAX_LENGTH,
        return_tensors="pt",
    )


train_encodings = tokenize_texts(
    train_df["question"].fillna("")
)

validation_encodings = tokenize_texts(
    validation_df["question"].fillna("")
)


train_labels = torch.tensor(
    [
        label2id[label]
        for label
        in train_df["difficulty"]
    ],
    dtype=torch.long,
)

validation_labels = torch.tensor(
    [
        label2id[label]
        for label
        in validation_df["difficulty"]
    ],
    dtype=torch.long,
)


# ============================================================
# DATASET CLASS
# ============================================================

class QuestionDataset(
    torch.utils.data.Dataset
):

    def __init__(
        self,
        encodings,
        labels,
    ):

        self.encodings = encodings
        self.labels = labels

    def __len__(self):
        return len(self.labels)

    def __getitem__(
        self,
        index,
    ):

        item = {
            key: value[index]
            for key, value
            in self.encodings.items()
        }

        item["labels"] = (
            self.labels[index]
        )

        return item


train_dataset = QuestionDataset(
    train_encodings,
    train_labels,
)

validation_dataset = QuestionDataset(
    validation_encodings,
    validation_labels,
)


train_loader = torch.utils.data.DataLoader(
    train_dataset,
    batch_size=BATCH_SIZE,
    shuffle=True,
)

validation_loader = torch.utils.data.DataLoader(
    validation_dataset,
    batch_size=BATCH_SIZE,
    shuffle=False,
)


# ============================================================
# MODEL
# ============================================================

print("\nLoading DistilBERT...")

model = (
    AutoModelForSequenceClassification
    .from_pretrained(
        MODEL_NAME,
        num_labels=len(labels),
        id2label=id2label,
        label2id=label2id,
    )
)


device = torch.device(
    "cuda"
    if torch.cuda.is_available()
    else "cpu"
)

model.to(device)

print(f"Device: {device}")


# ============================================================
# WEIGHTED LOSS
# ============================================================

weight_tensor = torch.tensor(
    class_weights,
    dtype=torch.float,
).to(device)

loss_function = (
    torch.nn.CrossEntropyLoss(
        weight=weight_tensor
    )
)


# ============================================================
# OPTIMIZER
# ============================================================

optimizer = torch.optim.AdamW(
    model.parameters(),
    lr=LEARNING_RATE,
)


# ============================================================
# TRAINING
# ============================================================

print("\nStarting weighted DistilBERT training...")

start_time = time.time()

for epoch in range(EPOCHS):

    model.train()

    total_loss = 0.0

    print(
        f"\nEpoch "
        f"{epoch + 1}/{EPOCHS}"
    )

    for batch_number, batch in enumerate(
        train_loader,
        start=1,
    ):

        optimizer.zero_grad()

        input_ids = (
            batch["input_ids"]
            .to(device)
        )

        attention_mask = (
            batch["attention_mask"]
            .to(device)
        )

        batch_labels = (
            batch["labels"]
            .to(device)
        )

        outputs = model(
            input_ids=input_ids,
            attention_mask=attention_mask,
        )

        logits = outputs.logits

        loss = loss_function(
            logits,
            batch_labels,
        )

        loss.backward()

        optimizer.step()

        total_loss += loss.item()

        if batch_number % 25 == 0:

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
        f"Epoch average loss: "
        f"{average_loss:.4f}"
    )


training_minutes = (
    time.time() - start_time
) / 60

print(
    f"\nTraining time: "
    f"{training_minutes:.2f} minutes"
)


# ============================================================
# VALIDATION
# ============================================================

print("\nRunning validation...")

model.eval()

predictions = []
true_labels = []

with torch.no_grad():

    for batch in validation_loader:

        input_ids = (
            batch["input_ids"]
            .to(device)
        )

        attention_mask = (
            batch["attention_mask"]
            .to(device)
        )

        outputs = model(
            input_ids=input_ids,
            attention_mask=attention_mask,
        )

        batch_predictions = (
            torch.argmax(
                outputs.logits,
                dim=1,
            )
            .cpu()
            .numpy()
        )

        predictions.extend(
            batch_predictions
        )

        true_labels.extend(
            batch["labels"]
            .numpy()
        )


predicted_names = [
    id2label[int(value)]
    for value in predictions
]

true_names = [
    id2label[int(value)]
    for value in true_labels
]


# ============================================================
# METRICS
# ============================================================

accuracy = accuracy_score(
    true_names,
    predicted_names,
)

macro_f1 = f1_score(
    true_names,
    predicted_names,
    average="macro",
)

weighted_f1 = f1_score(
    true_names,
    predicted_names,
    average="weighted",
)

report = classification_report(
    true_names,
    predicted_names,
    labels=labels,
    digits=4,
)

matrix = confusion_matrix(
    true_names,
    predicted_names,
    labels=labels,
)


# ============================================================
# DISPLAY
# ============================================================

print("\n======================================")
print("WEIGHTED DISTILBERT")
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
# SAVE MODEL
# ============================================================

model.save_pretrained(
    MODEL_DIR
)

tokenizer.save_pretrained(
    MODEL_DIR
)


# ============================================================
# SAVE RESULTS
# ============================================================

RESULT_PATH = (
    RESULTS_DIR
    / "jee_difficulty_distilbert_validation.txt"
)

with open(
    RESULT_PATH,
    "w",
    encoding="utf-8",
) as file:

    file.write(
        "JEE DIFFICULTY WEIGHTED DISTILBERT\n\n"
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
        f"Learning rate: "
        f"{LEARNING_RATE}\n"
    )

    file.write(
        f"Training time: "
        f"{training_minutes:.2f} minutes\n\n"
    )

    file.write(
        "Class weights:\n"
    )

    for label, weight in zip(
        labels,
        class_weights,
    ):

        file.write(
            f"{label}: "
            f"{weight:.4f}\n"
        )

    file.write(
        f"\nAccuracy: "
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


print("\nModel saved to:")
print(MODEL_DIR)

print("\nValidation results saved to:")
print(RESULT_PATH)