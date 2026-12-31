
import csv
from collections import Counter
from pathlib import Path

BASE = Path(__file__).resolve().parent.parent

DATASET = (
    BASE / "data" / "expanded" /
    "robovaani_master_dataset.csv"
)

with open(DATASET, encoding="utf-8-sig", newline="") as f:
    rows = list(csv.DictReader(f))

print("=" * 55)
print("ROBOVAANI EXPANDED DATASET ANALYSIS")
print("=" * 55)

print("\nTotal questions:", len(rows))

print("\nSUBJECT DISTRIBUTION")
subjects = Counter(
    row["subject"].strip() or "MISSING"
    for row in rows
)

for subject, count in subjects.most_common():
    print(f"{subject}: {count}")

print("\nCHAPTER DISTRIBUTION")

for subject in subjects:
    print(f"\n{subject}")

    chapters = Counter(
        row["chapter"].strip() or "MISSING"
        for row in rows
        if (row["subject"].strip() or "MISSING") == subject
    )

    for chapter, count in chapters.most_common():
        print(f"  {chapter}: {count}")

print("\nMISSING VALUES")

for column in [
    "class_level",
    "exam_type",
    "subject",
    "chapter",
    "difficulty",
    "answer",
    "source",
    "license",
]:
    missing = sum(
        not row[column].strip()
        for row in rows
    )
    print(f"{column}: {missing}")

print("\nREVIEW STATUS")

for status, count in Counter(
    row["review_status"] for row in rows
).items():
    print(f"{status}: {count}")

print("\n" + "=" * 55)
print("ANALYSIS COMPLETE")
print("=" * 55)
