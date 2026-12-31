
from pathlib import Path
import re
import unicodedata
import pandas as pd

BASE = Path(__file__).resolve().parent.parent

DATA = (
    BASE / "data" / "jee" / "topic"
    / "clean" / "physics_v2"
)

review = pd.read_csv(DATA / "leakage_review.csv")

splits = {
    name: pd.read_csv(DATA / f"{name}.csv")
    for name in ("train", "validation", "test")
}

def normalize(text):
    if pd.isna(text):
        return ""
    text = unicodedata.normalize("NFKC", str(text))
    text = re.sub(r"\s+", " ", text)
    return text.strip().casefold()

def find_matches(df, question):
    target = normalize(question)
    return df.index[
        df["question"].map(normalize) == target
    ].tolist()

rows = []

for i, pair in review.iterrows():
    test_matches = find_matches(
        splits["test"], pair["test_question"]
    )

    ref_split = str(pair["reference_split"])
    ref_matches = find_matches(
        splits[ref_split], pair["reference_question"]
    )

    rows.append({
        "review_row": i + 1,
        "status": pair["review_status"],
        "similarity": pair["similarity"],
        "test_row": test_matches[0] if len(test_matches) == 1 else None,
        "reference_split": ref_split,
        "reference_row": ref_matches[0] if len(ref_matches) == 1 else None,
        "test_match_count": len(test_matches),
        "reference_match_count": len(ref_matches),
    })

result = pd.DataFrame(rows)

output = DATA / "leakage_row_mapping.csv"
result.to_csv(output, index=False)

print("PHYSICS LEAKAGE ROW MAPPING")
print(result.to_string(index=False))

print("\nUnresolved test matches:",
      (result["test_match_count"] != 1).sum())

print("Unresolved reference matches:",
      (result["reference_match_count"] != 1).sum())

print("\nSaved:", output)
print("No dataset rows were modified.")
