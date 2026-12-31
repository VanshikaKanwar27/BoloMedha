import hashlib
import re
from pathlib import Path
import pandas as pd
base = Path("01_educational_models/data/expanded/chemistry")
candidates = pd.read_csv(
    base / "chemistry_v4_evaluation_candidates.csv"
)
previous = pd.read_csv(
    base / "chemistry_v4_review_sample.csv"
)
def normalize(text):
    return re.sub(r"\s+", " ", str(text)).strip().lower()
def question_hash(text):
    return hashlib.sha256(
        normalize(text).encode("utf-8")
    ).hexdigest()
previous_hashes = set(
    previous["question"].map(question_hash)
)
fresh = candidates[
    ~candidates["question"].map(question_hash).isin(previous_hashes)
].copy()
fresh = fresh[
    fresh["question"].notna()
    & ~fresh["question"].str.contains(
        r"\[IMAGE\]", case=False, regex=True, na=False
    )
    & (fresh["question"].str.len() >= 80)
].copy()
fresh = fresh.drop_duplicates(
    subset=["question"]
)
# Select up to five questions per available chapter.
sample = pd.concat(
    [
        group.sample(
            n=min(5, len(group)),
            random_state=42
        )
        for _, group in fresh.groupby("chapter_candidate")
    ],
    ignore_index=True
)
sample = sample.sample(
    frac=1, random_state=42
).reset_index(drop=True)
review = sample[
    ["chapter_candidate", "question", "original_split"]
].copy()
review.insert(
    0, "review_id", range(1, len(review) + 1)
)
review["chapter_label_correct"] = ""
review["question_text_complete"] = ""
review["review_notes"] = ""
output = base / "chemistry_v6_fresh_manual_review.csv"
review.to_csv(
    output, index=False, encoding="utf-8-sig"
)
print("FRESH CHEMISTRY REVIEW SAMPLE")
print("Previously reviewed:", len(previous))
print("Remaining after filtering:", len(fresh))
print("Selected:", len(review))
print("Chapters:", review["chapter_candidate"].nunique())
print("Original splits:")
print(review["original_split"].value_counts())
print("Saved to:", output)
