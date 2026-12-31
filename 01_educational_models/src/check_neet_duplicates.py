
import csv
import hashlib
import re
from collections import Counter
from pathlib import Path

BASE = Path(__file__).resolve().parent.parent
DATA = BASE / "data"

BIOLOGY = (
    DATA / "expanded" / "external_sources"
    / "neet_biology_review.csv"
)

PROTECTED = (
    DATA / "expanded"
    / "protected_evaluation_questions.csv"
)

MASTER = (
    DATA / "expanded"
    / "robovaani_master_dataset.csv"
)


def load_csv(path):
    with open(path, encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f))


def normalize(text):
    text = text.casefold()
    text = re.sub(r"[^\w\s]", " ", text)
    return " ".join(text.split())


biology = load_csv(BIOLOGY)
protected = load_csv(PROTECTED)
master = load_csv(MASTER)

protected_texts = {
    normalize(row["question"])
    for row in protected
}

master_texts = {
    normalize(row["question"])
    for row in master
}

biology_texts = [
    normalize(row["question"])
    for row in biology
]

counts = Counter(biology_texts)

internal_duplicates = sum(
    count - 1
    for count in counts.values()
    if count > 1
)

protected_matches = sum(
    text in protected_texts
    for text in biology_texts
)

master_matches = sum(
    text in master_texts
    for text in biology_texts
)

empty_questions = sum(
    not text for text in biology_texts
)

print("=" * 55)
print("ROBOVAANI NEET BIOLOGY DUPLICATE AUDIT")
print("=" * 55)

print("Biology questions:", len(biology))
print("Internal duplicate rows:", internal_duplicates)
print("Matches with protected evaluation:", protected_matches)
print("Matches with JEE master:", master_matches)
print("Empty questions:", empty_questions)

print("\nNo files were modified.")
print("Near-duplicate review is still required.")
