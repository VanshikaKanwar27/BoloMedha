
from pathlib import Path
import pandas as pd

BASE = Path(__file__).resolve().parent.parent

SOURCE = (
    BASE / "data" / "jee" / "topic"
    / "clean" / "physics_original_backup"
)

REVIEW = (
    BASE / "results"
    / "jee_physics_topic_leakage_reviewed.csv"
)

OUTPUT = (
    BASE / "data" / "jee" / "topic"
    / "clean" / "physics_v2"
)

OUTPUT.mkdir(parents=True, exist_ok=True)

train = pd.read_csv(SOURCE / "train.csv")
val = pd.read_csv(SOURCE / "validation.csv")
test = pd.read_csv(SOURCE / "test.csv")
review = pd.read_csv(REVIEW)

print("PHYSICS DATASET V2 PREPARATION")
print("Original train:", len(train))
print("Original validation:", len(val))
print("Original test:", len(test))

print("\nReview status:")
print(review["review_status"].value_counts())

# Preserve original datasets.
train.to_csv(OUTPUT / "train.csv", index=False)
val.to_csv(OUTPUT / "validation.csv", index=False)
test.to_csv(OUTPUT / "test.csv", index=False)

# Save review decisions separately.
review.to_csv(
    OUTPUT / "leakage_review.csv",
    index=False
)

print("\nFiles saved to:", OUTPUT)
print("Original datasets preserved.")
print(
    "NOTE: V2 is a staging copy. "
    "Leakage has not yet been removed."
)
