
import csv
import hashlib
from pathlib import Path

BASE = Path(__file__).resolve().parent.parent

SOURCE = (
    BASE / "data" / "jee" / "topic" /
    "clean" / "jee_topic_final.csv"
)

DEST = (
    BASE / "data" / "expanded" /
    "robovaani_master_dataset.csv"
)

COLUMNS = [
    "question_id",
    "class_level",
    "exam_type",
    "subject",
    "chapter",
    "topic",
    "difficulty",
    "question",
    "answer",
    "source",
    "license",
    "review_status",
]


def normalize_question(text):
    return " ".join(text.lower().split())


with open(SOURCE, encoding="utf-8-sig", newline="") as f:
    source_rows = list(csv.DictReader(f))

with open(DEST, encoding="utf-8-sig", newline="") as f:
    existing_rows = list(csv.DictReader(f))

seen = {
    normalize_question(row["question"])
    for row in existing_rows
    if row.get("question", "").strip()
}

added = 0
duplicates = 0

for row in source_rows:
    question = row.get("question", "").strip()

    if not question:
        continue

    normalized = normalize_question(question)

    if normalized in seen:
        duplicates += 1
        continue

    seen.add(normalized)

    question_id = row.get("question_id", "").strip()

    if not question_id:
        question_id = hashlib.sha256(
            normalized.encode("utf-8")
        ).hexdigest()[:16]

    existing_rows.append({
        "question_id": question_id,
        "class_level": "",
        "exam_type": "JEE",
        "subject": row.get("subject", ""),
        "chapter": row.get("topic", ""),
        "topic": row.get("subtopic_raw", ""),
        "difficulty": "",
        "question": question,
        "answer": "",
        "source": row.get("source_paper", ""),
        "license": "",
        "review_status": "pending",
    })

    added += 1

with open(DEST, "w", encoding="utf-8", newline="") as f:
    writer = csv.DictWriter(f, fieldnames=COLUMNS)
    writer.writeheader()
    writer.writerows(existing_rows)

print("=" * 50)
print("ROBOVAANI JEE DATA IMPORT")
print("=" * 50)
print("Source rows:", len(source_rows))
print("New questions added:", added)
print("Duplicates skipped:", duplicates)
print("Total master rows:", len(existing_rows))
print("Saved to:", DEST)
