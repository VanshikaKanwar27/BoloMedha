
import csv
import re
from collections import defaultdict
from pathlib import Path

BASE = Path(__file__).resolve().parent.parent

SOURCE = (
    BASE / "data" / "expanded" /
    "external_sources" / "neet_biology_conflicts.csv"
)

def normalize(text):
    text = text.casefold()
    text = re.sub(r"[^\w\s]", " ", text)
    return " ".join(text.split())

with open(SOURCE, encoding="utf-8-sig", newline="") as f:
    rows = list(csv.DictReader(f))

groups = defaultdict(list)

for row in rows:
    groups[normalize(row["question"])].append(row)

print("=" * 55)
print("NEET BIOLOGY CONFLICT REVIEW")
print("=" * 55)

print("Total flagged rows:", len(rows))
print("Unique conflicting questions:", len(groups))

for index, group in enumerate(groups.values(), start=1):
    print(f"\n{'=' * 55}")
    print(f"CONFLICT GROUP {index}")
    print("=" * 55)

    for row in group:
        print("\nID:", row["question_id"])
        print("Question:", row["question"])
        print("Choices:", row["choices"])
        print("Answer:", row["answer"])

print("\nReview complete. No files modified.")
