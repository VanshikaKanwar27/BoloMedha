
import ast
import csv
import json
from pathlib import Path

import requests
from sklearn.metrics import accuracy_score, f1_score

BASE = Path(__file__).resolve().parent.parent

DATA = BASE / "data" / "robovaani_chapter_pilot_30.csv"
APP = BASE / "src" / "chapter_taxonomy.py"
OUTPUT = BASE / "results" / "qwen_full_chapter_results.csv"

# Read the exact chapter lists from the Streamlit app,
# without executing Streamlit or loading ML models.
source = ast.parse(APP.read_text(encoding="utf-8"))

chapters = None

for node in source.body:
    if isinstance(node, ast.Assign):
        for target in node.targets:
            if isinstance(target, ast.Name) and target.id == "CHAPTERS":
                chapters = ast.literal_eval(node.value)
                break

if chapters is None:
    raise RuntimeError("CHAPTERS not found in Streamlit app")

with open(DATA, newline="", encoding="utf-8-sig") as f:
    rows = list(csv.DictReader(f))

results = []

print("ROBOVAANI FULL CHAPTER EVALUATION")
print("=" * 45)

for subject, labels in chapters.items():
    print(f"{subject}: {len(labels)} allowed chapters")

for i, row in enumerate(rows, start=1):
    subject = row["subject"]
    question = row["question"]
    expected = row["expected_chapter"]

    if subject not in chapters:
        raise ValueError(f"Unknown subject: {subject}")

    labels = chapters[subject]

    if expected not in labels:
        raise ValueError(
            f"Expected chapter '{expected}' is not in "
            f"the approved list for {subject}"
        )

    prompt = f"""
You are an educational question classifier.

Subject: {subject}

Choose exactly ONE chapter from this list:
{json.dumps(labels)}

Question:
{question}

Return ONLY valid JSON:
{{"chapter": "exact chapter name"}}

Do not explain the answer.
"""

    prediction = "ERROR"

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

        raw = response.json()["response"]
        prediction = json.loads(raw)["chapter"]

        if prediction not in labels:
            prediction = "INVALID_LABEL"

    except Exception as error:
        print(f"Error on question {i}: {error}")

    correct = prediction == expected

    results.append({
        "subject": subject,
        "question": question,
        "expected_chapter": expected,
        "predicted_chapter": prediction,
        "correct": correct,
    })

    print(
        f"{i}/{len(rows)} | {subject} | "
        f"Expected: {expected} | "
        f"Predicted: {prediction} | "
        f"{'CORRECT' if correct else 'WRONG'}"
    )

OUTPUT.parent.mkdir(parents=True, exist_ok=True)

with open(OUTPUT, "w", newline="", encoding="utf-8") as f:
    writer = csv.DictWriter(
        f,
        fieldnames=[
            "subject",
            "question",
            "expected_chapter",
            "predicted_chapter",
            "correct",
        ],
    )
    writer.writeheader()
    writer.writerows(results)

print("\n" + "=" * 45)
print("FULL CHAPTER EVALUATION RESULTS")
print("=" * 45)

all_actual = []
all_predicted = []

for subject in chapters:
    subset = [r for r in results if r["subject"] == subject]

    if not subset:
        continue

    actual = [r["expected_chapter"] for r in subset]
    predicted = [r["predicted_chapter"] for r in subset]

    all_actual.extend(actual)
    all_predicted.extend(predicted)

    accuracy = accuracy_score(actual, predicted)
    macro_f1 = f1_score(
        actual,
        predicted,
        labels=chapters[subject],
        average="macro",
        zero_division=0,
    )

    print(f"\n{subject}")
    print(f"Questions: {len(subset)}")
    print(f"Accuracy: {accuracy:.2%}")
    print(f"Macro F1 (all allowed chapters): {macro_f1:.4f}")

print("\nOVERALL")
print(f"Total questions: {len(results)}")
print(
    f"Accuracy: "
    f"{accuracy_score(all_actual, all_predicted):.2%}"
)

print(f"\nResults saved to:\n{OUTPUT}")
