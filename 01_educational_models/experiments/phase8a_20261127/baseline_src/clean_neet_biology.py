
import csv
import re
from collections import defaultdict
from pathlib import Path

BASE = Path(__file__).resolve().parent.parent

SOURCE = (
    BASE / "data" / "expanded" /
    "external_sources" / "neet_biology_review.csv"
)

OUTPUT_DIR = SOURCE.parent
CLEAN = OUTPUT_DIR / "neet_biology_clean.csv"
CONFLICTS = OUTPUT_DIR / "neet_biology_conflicts.csv"


def normalize(text):
    text = text.casefold()
    text = re.sub(r"[^\w\s]", " ", text)
    return " ".join(text.split())


with open(SOURCE, encoding="utf-8-sig", newline="") as f:
    reader = csv.DictReader(f)
    columns = reader.fieldnames
    rows = list(reader)

groups = defaultdict(list)

for row in rows:
    groups[normalize(row["question"])].append(row)

clean_rows = []
conflict_rows = []
duplicates_removed = 0

for question, group in groups.items():
    # Check whether duplicate questions agree
    # on their options and answer.
    signatures = {
        (
            normalize(row["choices"]),
            row["answer"].strip().upper()
        )
        for row in group
    }

    if len(signatures) > 1:
        conflict_rows.extend(group)
        continue

    clean_rows.append(group[0])
    duplicates_removed += len(group) - 1


def save_csv(path, data):
    with open(path, "w", encoding="utf-8", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=columns)
        writer.writeheader()
        writer.writerows(data)


save_csv(CLEAN, clean_rows)
save_csv(CONFLICTS, conflict_rows)

print("=" * 55)
print("ROBOVAANI BIOLOGY CLEANING")
print("=" * 55)
print("Original rows:", len(rows))
print("Duplicates removed:", duplicates_removed)
print("Clean candidate rows:", len(clean_rows))
print("Rows requiring conflict review:", len(conflict_rows))
print("Clean file:", CLEAN)
print("Conflict file:", CONFLICTS)
print("\nOriginal dataset unchanged.")
print("Chapter labels and licensing still need review.")
