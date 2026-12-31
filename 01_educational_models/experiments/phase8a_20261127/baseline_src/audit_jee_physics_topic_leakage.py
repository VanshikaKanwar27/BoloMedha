
from pathlib import Path

import pandas as pd
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity

BASE = Path(__file__).resolve().parent.parent

DATA = (
    BASE / "data" / "jee" / "topic"
    / "clean" / "splits" / "physics"
)

RESULTS = BASE / "results"
RESULTS.mkdir(parents=True, exist_ok=True)

train = pd.read_csv(DATA / "train.csv")
val = pd.read_csv(DATA / "validation.csv")
test = pd.read_csv(DATA / "test.csv")

# Audit only: do not modify datasets.
reference = pd.concat(
    [train.assign(split="train"),
     val.assign(split="validation")],
    ignore_index=True,
)

vectorizer = TfidfVectorizer(
    lowercase=True,
    ngram_range=(1, 2),
    analyzer="word",
)

combined_text = pd.concat(
    [
        reference["question"].fillna(""),
        test["question"].fillna(""),
    ],
    ignore_index=True,
)

features = vectorizer.fit_transform(combined_text)

reference_features = features[:len(reference)]
test_features = features[len(reference):]

similarities = cosine_similarity(
    test_features,
    reference_features,
)

rows = []

for test_index, scores in enumerate(similarities):
    reference_index = scores.argmax()
    score = float(scores[reference_index])

    if score >= 0.75:
        rows.append({
            "similarity": round(score, 4),
            "test_topic": test.iloc[test_index]["topic"],
            "reference_topic": reference.iloc[
                reference_index
            ]["topic"],
            "reference_split": reference.iloc[
                reference_index
            ]["split"],
            "test_question": test.iloc[
                test_index
            ]["question"],
            "reference_question": reference.iloc[
                reference_index
            ]["question"],
        })

report = pd.DataFrame(rows)

output = RESULTS / "jee_physics_topic_leakage_audit.csv"
report.to_csv(output, index=False)

print("PHYSICS NEAR-DUPLICATE AUDIT")
print("Train:", len(train))
print("Validation:", len(val))
print("Test:", len(test))
print("Potential near-duplicates:", len(report))

if not report.empty:
    print("\nPotential overlap by topic:")
    print(report["test_topic"].value_counts())

    print("\nHighest similarity examples:")
    print(
        report[
            ["similarity", "test_topic", "reference_topic"]
        ].head(10).to_string(index=False)
    )

print("\nReport saved:", output)
print("No datasets were modified.")
