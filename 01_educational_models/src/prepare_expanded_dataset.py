
import csv
from pathlib import Path

BASE = Path(__file__).resolve().parent.parent
DATA_DIR = BASE / "data" / "expanded"

DATA_DIR.mkdir(parents=True, exist_ok=True)

columns = [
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

output = DATA_DIR / "robovaani_master_dataset.csv"

if not output.exists():
    with open(output, "w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        writer.writerow(columns)

    print("Created master dataset:", output)
else:
    print("Master dataset already exists:", output)

with open(output, newline="", encoding="utf-8") as f:
    reader = csv.DictReader(f)
    rows = list(reader)

print("Total questions:", len(rows))
print("Columns:", ", ".join(columns))
