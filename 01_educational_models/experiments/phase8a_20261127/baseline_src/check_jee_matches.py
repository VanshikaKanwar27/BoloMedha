
import csv
from pathlib import Path
from collections import Counter

BASE = Path(__file__).resolve().parent.parent
DATA = BASE / "data"

TOPICS = DATA / "jee/topic/clean/jee_topic_final.csv"
DIFFICULTY = DATA / "jee/difficulty_splits/jee_difficulty_final_clean.csv"


def load_csv(path):
    with open(path, encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f))


topics = load_csv(TOPICS)
difficulty = load_csv(DIFFICULTY)

difficulty_by_id = {}

for row in difficulty:
    qid = row["question_id"].strip()
    if qid:
        difficulty_by_id.setdefault(qid, []).append(row)

matched = 0
unmatched = 0
ambiguous = 0
labels = Counter()

for row in topics:
    qid = row["question_id"].strip()
    candidates = difficulty_by_id.get(qid, [])

    if len(candidates) == 1:
        if (
            candidates[0]["question"].strip()
            != row["question"].strip()
        ):
            ambiguous += 1
            continue

        matched += 1
        labels[candidates[0]["difficulty"].strip()] += 1

    elif len(candidates) > 1:
        ambiguous += 1
    else:
        unmatched += 1

print("=" * 55)
print("JEE CHAPTER + DIFFICULTY MATCHING")
print("=" * 55)

print("Chapter-labeled questions:", len(topics))
print("Difficulty-labeled questions:", len(difficulty))
print("Exact ID and text matches:", matched)
print("No ID match:", unmatched)
print("Ambiguous or mismatched:", ambiguous)

print("\nMATCHED DIFFICULTY DISTRIBUTION")

for label, count in labels.most_common():
    print(f"{label or 'MISSING'}: {count}")

print("\nNo files were modified.")
