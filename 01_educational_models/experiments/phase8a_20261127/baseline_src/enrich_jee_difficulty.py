
import csv
import shutil
from collections import defaultdict
from datetime import datetime
from pathlib import Path

BASE = Path(__file__).resolve().parent.parent
DATA = BASE / "data"

MASTER = DATA / "expanded" / "robovaani_master_dataset.csv"
SOURCE = DATA / "jee" / "difficulty_splits" / "jee_difficulty_final_clean.csv"

def read_csv(path):
    with open(path, encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f))

master = read_csv(MASTER)
difficulty = read_csv(SOURCE)

# Match by both question ID and exact question text.
lookup = defaultdict(list)

for row in difficulty:
    key = (
        row["question_id"].strip(),
        row["question"].strip()
    )
    lookup[key].append(row)

updated = 0
skipped = 0
conflicts = 0

for row in master:
    key = (
        row["question_id"].strip(),
        row["question"].strip()
    )

    matches = lookup.get(key, [])

    if len(matches) != 1:
        skipped += 1
        continue

    label = matches[0]["difficulty"].strip()

    if label not in {"Easy", "Moderate", "Tough"}:
        skipped += 1
        continue

    current = row["difficulty"].strip()

    if current and current != label:
        conflicts += 1
        continue

    if not current:
        row["difficulty"] = label
        updated += 1

# Always create a backup before saving.
timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
backup = MASTER.with_name(
    f"robovaani_master_backup_{timestamp}.csv"
)

shutil.copy2(MASTER, backup)

if master:
    fieldnames = list(master[0].keys())
else:
    fieldnames = [
        "question_id", "class_level", "exam_type",
        "subject", "chapter", "topic", "difficulty",
        "question", "answer", "source", "license",
        "review_status"
    ]

with open(MASTER, "w", encoding="utf-8", newline="") as f:
    writer = csv.DictWriter(f, fieldnames=fieldnames)
    writer.writeheader()
    writer.writerows(master)

print("=" * 55)
print("ROBOVAANI DIFFICULTY ENRICHMENT")
print("=" * 55)
print("New difficulty labels added:", updated)
print("Skipped / unmatched:", skipped)
print("Conflicting existing labels:", conflicts)
print("Total master questions:", len(master))
print("Backup:", backup)
print("Updated:", MASTER)
