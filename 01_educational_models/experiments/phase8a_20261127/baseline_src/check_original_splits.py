
import csv
from collections import Counter, defaultdict
from pathlib import Path

BASE = Path(__file__).resolve().parent.parent
DATA = BASE / "data"

MASTER = DATA / "expanded" / "robovaani_master_dataset.csv"
TOPICS = DATA / "jee" / "topic" / "clean" / "jee_topic_final.csv"

def load_csv(path):
    with open(path, encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f))

master = load_csv(MASTER)
topics = load_csv(TOPICS)

def key(row):
    return (
        row["question_id"].strip(),
        " ".join(row["question"].lower().split())
    )

split_lookup = defaultdict(set)

for row in topics:
    split_lookup[key(row)].add(
        row.get("original_split", "").strip().lower()
    )

counts = Counter()
unmatched = 0
conflicts = 0

for row in master:
    splits = split_lookup.get(key(row), set())

    if not splits:
        unmatched += 1
    elif len(splits) > 1:
        conflicts += 1
    else:
        counts[next(iter(splits)) or "missing"] += 1

print("=" * 55)
print("ROBOVAANI ORIGINAL SPLIT AUDIT")
print("=" * 55)

for split, count in counts.most_common():
    print(f"{split}: {count}")

print("Unmatched:", unmatched)
print("Conflicting splits:", conflicts)
print("Total master questions:", len(master))
print("\nNo files were modified.")
