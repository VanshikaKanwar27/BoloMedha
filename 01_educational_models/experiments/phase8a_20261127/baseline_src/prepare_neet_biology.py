
import csv
from pathlib import Path
from datasets import load_dataset

BASE = Path(__file__).resolve().parent.parent

OUTPUT = (
    BASE / "data" / "expanded" /
    "external_sources" / "neet_biology_review.csv"
)

dataset = load_dataset(
    "sweatSmile/neet-biology-qa",
    split="train"
)

OUTPUT.parent.mkdir(parents=True, exist_ok=True)

columns = [
    "question_id",
    "question",
    "subject",
    "choices",
    "answer",
    "chapter",
    "source",
    "review_status",
]

with open(OUTPUT, "w", encoding="utf-8", newline="") as f:
    writer = csv.DictWriter(f, fieldnames=columns)
    writer.writeheader()

    for index, row in enumerate(dataset):
        writer.writerow({
            "question_id": f"neet_bio_{index + 1:04d}",
            "question": row["question"],
            "subject": "Biology",
            "choices": " | ".join(row["choices"]),
            "answer": row["answer"],
            "chapter": "",
            "source": "sweatSmile/neet-biology-qa",
            "review_status": "pending",
        })

print("=" * 50)
print("ROBOVAANI NEET BIOLOGY PREPARATION")
print("=" * 50)
print("Questions saved:", len(dataset))
print("Output:", OUTPUT)
print("Chapter labels: pending")
print("Review status: pending")
print("Master dataset unchanged.")
