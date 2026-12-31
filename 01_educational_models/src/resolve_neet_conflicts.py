
import csv
import re
from collections import defaultdict
from pathlib import Path

BASE = Path(__file__).resolve().parent.parent
FOLDER = BASE / "data" / "expanded" / "external_sources"

CLEAN = FOLDER / "neet_biology_clean.csv"
CONFLICTS = FOLDER / "neet_biology_conflicts.csv"

OUTPUT = FOLDER / "neet_biology_resolved.csv"
REVIEW = FOLDER / "neet_biology_manual_review.csv"

def normalize(text):
    text = text.casefold()
    text = re.sub(r"[^\w\s]", " ", text)
    return " ".join(text.split())

def read_csv(path):
    with open(path, encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f))

clean = read_csv(CLEAN)
conflicts = read_csv(CONFLICTS)

groups = defaultdict(list)

for row in conflicts:
    groups[normalize(row["question"])].append(row)

# Representative IDs selected after reviewing the conflict report.
# These are proposed selections, not independently verified labels.
selected_ids = {
    "neet_bio_0003", "neet_bio_0009",
    "neet_bio_0050", "neet_bio_0069",
    "neet_bio_0078", "neet_bio_0102",
    "neet_bio_0105", "neet_bio_0111",
    "neet_bio_0125", "neet_bio_0131",
    "neet_bio_0134", "neet_bio_0152",
    "neet_bio_0161", "neet_bio_0168",
    "neet_bio_0176", "neet_bio_0185",
    "neet_bio_0203", "neet_bio_0244",
    "neet_bio_0248", "neet_bio_0253",
    "neet_bio_0288", "neet_bio_0314",
    "neet_bio_0334", "neet_bio_0436",
    "neet_bio_0479", "neet_bio_0539",
    "neet_bio_0601",
}

resolved = list(clean)
manual_review = []
selected_count = 0

for group in groups.values():
    selected = [
        row for row in group
        if row["question_id"] in selected_ids
    ]

    if len(selected) == 1:
        row = selected[0].copy()
        row["review_status"] = "pending"
        resolved.append(row)
        selected_count += 1
    else:
        manual_review.extend(group)

def save_csv(path, rows, columns):
    with open(path, "w", encoding="utf-8", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=columns)
        writer.writeheader()
        writer.writerows(rows)

columns = list(clean[0].keys())

save_csv(OUTPUT, resolved, columns)
save_csv(REVIEW, manual_review, columns)

print("=" * 55)
print("ROBOVAANI BIOLOGY CONFLICT RESOLUTION")
print("=" * 55)
print("Previously clean candidates:", len(clean))
print("Conflict groups:", len(groups))
print("Representative questions selected:", selected_count)
print("Total consolidated candidates:", len(resolved))
print("Rows requiring manual review:", len(manual_review))
print("Resolved file:", OUTPUT)
print("Manual review file:", REVIEW)
print("\nAll selected questions remain pending review.")
print("Original files unchanged.")
