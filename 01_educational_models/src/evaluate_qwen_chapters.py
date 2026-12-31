
import csv
import json
from pathlib import Path

import requests
from sklearn.metrics import accuracy_score, f1_score

BASE = Path(__file__).resolve().parent.parent
DATA = BASE / "data" / "robovaani_chapter_pilot_30.csv"
OUTPUT = BASE / "results" / "qwen_chapter_pilot_results.csv"

# Match the approved labels used by the Streamlit app.
import sys
sys.path.insert(0, str(Path(__file__).resolve().parent))

# Instead of importing the Streamlit app, read the chapter
# labels from the evaluation CSV for this pilot.
with open(DATA, newline="", encoding="utf-8") as f:
    rows = list(csv.DictReader(f))

chapter_lists = {}
for row in rows:
    chapter_lists.setdefault(row["subject"], set()).add(
        row["expected_chapter"]
    )

results = []

for i, row in enumerate(rows, 1):
    subject = row["subject"]
    labels = sorted(chapter_lists[subject])

    prompt = f"""
Classify this educational question into exactly one chapter.

Subject: {subject}
Allowed chapters: {json.dumps(labels)}
Question: {row["question"]}

Return only JSON:
{{"chapter": "exact chapter name"}}
"""

    try:
        response = requests.post(
            "http://localhost:11434/api/generate",
            json={
                "model": "qwen2.5:1.5b",
                "prompt": prompt,
                "stream": False,
                "format": "json",
                "options": {"temperature": 0},
            },
            timeout=180,
        )
        response.raise_for_status()
        prediction = json.loads(
            response.json()["response"]
        )["chapter"]

        if prediction not in labels:
            prediction = "INVALID_LABEL"

    except Exception as error:
        prediction = "ERROR"
        print(f"Question {i} failed: {error}")

    result = dict(row)
    result["predicted_chapter"] = prediction
    result["correct"] = prediction == row["expected_chapter"]
    results.append(result)

    print(
        f"{i}/{len(rows)} | {subject} | "
        f"Expected: {row['expected_chapter']} | "
        f"Predicted: {prediction}"
    )

OUTPUT.parent.mkdir(parents=True, exist_ok=True)

with open(OUTPUT, "w", newline="", encoding="utf-8") as f:
    writer = csv.DictWriter(f, fieldnames=list(results[0]))
    writer.writeheader()
    writer.writerows(results)

print("\nPILOT EVALUATION RESULTS")

for subject in chapter_lists:
    subset = [r for r in results if r["subject"] == subject]
    actual = [r["expected_chapter"] for r in subset]
    predicted = [r["predicted_chapter"] for r in subset]

    print(f"\n{subject}")
    print(f"Accuracy: {accuracy_score(actual, predicted):.2%}")
    print(
        "Macro F1:",
        round(
            f1_score(
                actual,
                predicted,
                labels=sorted(chapter_lists[subject]),
                average="macro",
                zero_division=0,
            ),
            4,
        ),
    )

print(f"\nSaved results to: {OUTPUT}")
