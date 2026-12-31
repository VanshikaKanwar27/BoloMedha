
from pathlib import Path

import numpy as np
import pandas as pd
import torch

from sklearn.metrics import accuracy_score, f1_score
from transformers import (
    AutoTokenizer,
    AutoModelForSequenceClassification,
    Trainer,
    TrainingArguments,
)

BASE_DIR = Path(__file__).resolve().parent.parent

DATA_DIR = (
    BASE_DIR / "data" / "jee" / "topic"
    / "clean" / "splits" / "physics"
)

MODEL_DIR = BASE_DIR / "models" / "jee_physics_topic_distilbert"
RESULT_DIR = BASE_DIR / "results"

MODEL_DIR.mkdir(parents=True, exist_ok=True)
RESULT_DIR.mkdir(parents=True, exist_ok=True)

train = pd.read_csv(DATA_DIR / "train.csv")
val = pd.read_csv(DATA_DIR / "validation.csv")

labels = sorted(train["topic"].unique())
label2id = {label: i for i, label in enumerate(labels)}
id2label = {i: label for label, i in label2id.items()}

checkpoint = "distilbert-base-uncased"

tokenizer = AutoTokenizer.from_pretrained(checkpoint)

class TopicDataset(torch.utils.data.Dataset):
    def __init__(self, dataframe):
        self.encodings = tokenizer(
            dataframe["question"].fillna("").astype(str).tolist(),
            truncation=True,
            padding="max_length",
            max_length=192,
        )
        self.labels = [
            label2id[label]
            for label in dataframe["topic"]
        ]

    def __len__(self):
        return len(self.labels)

    def __getitem__(self, idx):
        item = {
            key: torch.tensor(value[idx])
            for key, value in self.encodings.items()
        }
        item["labels"] = torch.tensor(self.labels[idx])
        return item

train_dataset = TopicDataset(train)
val_dataset = TopicDataset(val)

model = AutoModelForSequenceClassification.from_pretrained(
    checkpoint,
    num_labels=len(labels),
    id2label=id2label,
    label2id=label2id,
)

def compute_metrics(eval_pred):
    logits, true_labels = eval_pred
    predictions = np.argmax(logits, axis=-1)

    return {
        "accuracy": accuracy_score(true_labels, predictions),
        "macro_f1": f1_score(
            true_labels,
            predictions,
            average="macro",
            zero_division=0,
        ),
        "weighted_f1": f1_score(
            true_labels,
            predictions,
            average="weighted",
            zero_division=0,
        ),
    }

args = TrainingArguments(
    output_dir=str(MODEL_DIR / "checkpoints"),
    num_train_epochs=3,
    per_device_train_batch_size=8,
    per_device_eval_batch_size=8,
    learning_rate=2e-5,
    weight_decay=0.01,
    eval_strategy="epoch",
    save_strategy="no",
    logging_strategy="epoch",
    report_to="none",
    use_cpu=True,
    seed=42,
)

trainer = Trainer(
    model=model,
    args=args,
    train_dataset=train_dataset,
    eval_dataset=val_dataset,
    compute_metrics=compute_metrics,
)

print("\nPHYSICS TOPIC EXPERIMENT 4")
print("Training:", len(train))
print("Validation:", len(val))
print("Classes:", len(labels))
print("Device: CPU")

trainer.train()

metrics = trainer.evaluate()

print("\nFINAL VALIDATION METRICS")
print(metrics)

trainer.save_model(str(MODEL_DIR))
tokenizer.save_pretrained(str(MODEL_DIR))

result_path = RESULT_DIR / "jee_physics_topic_distilbert.txt"

result_path.write_text(
    str(metrics),
    encoding="utf-8",
)

print("\nModel saved:", MODEL_DIR)
print("Results saved:", result_path)
