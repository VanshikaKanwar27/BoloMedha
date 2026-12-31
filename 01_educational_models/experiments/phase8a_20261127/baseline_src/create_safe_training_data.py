
import csv
import hashlib
from pathlib import Path
from training_protection import evaluation_hashes

BASE = Path(__file__).resolve().parent.parent
DATA = BASE / "data" / "expanded"

MASTER = DATA / "robovaani_master_dataset.csv"
PROTECTED = DATA / "protected_evaluation_questions.csv"
OUTPUT = DATA / "robovaani_training_candidates.csv"


def read_csv(path):
    with open(path, encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f))


def question_hash(text):
    normalized = " ".join(text.casefold().split())
    return hashlib.sha256(
        normalized.encode("utf-8")
    ).hexdigest()


master = read_csv(MASTER)
protected = read_csv(PROTECTED)

protected_hashes = {
    row["question_hash"]
    for row in protected
}

# Protect newly versioned evaluation data even when the historical protection
# snapshot has not been regenerated. Do not modify that snapshot or master data.
protected_hashes.update(evaluation_hashes(BASE / "data" / "evaluation"))

safe_rows = []
excluded = 0
missing_questions = 0

for row in master:
    question = row["question"].strip()

    if not question:
        missing_questions += 1
        continue

    if question_hash(question) in protected_hashes:
        excluded += 1
        continue

    safe_rows.append(row)

with open(OUTPUT, "w", encoding="utf-8", newline="") as f:
    writer = csv.DictWriter(
        f,
        fieldnames=list(master[0].keys())
    )
    writer.writeheader()
    writer.writerows(safe_rows)

print("=" * 55)
print("ROBOVAANI TRAINING CANDIDATE FILTER")
print("=" * 55)
print("Original master questions:", len(master))
print("Protected questions excluded:", excluded)
print("Missing questions skipped:", missing_questions)
print("Remaining training candidates:", len(safe_rows))
print("Saved to:", OUTPUT)
print("\nMaster dataset was not modified.")
print("Candidates still require label and license review.")
