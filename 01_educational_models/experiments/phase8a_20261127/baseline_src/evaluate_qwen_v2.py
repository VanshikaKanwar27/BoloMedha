
import ast
import csv
import json
from pathlib import Path

import requests
from sklearn.metrics import accuracy_score, f1_score

BASE = Path(__file__).resolve().parent.parent

DATA = BASE / "data" / "robovaani_chapter_pilot_30.csv"
APP = BASE / "src" / "chapter_taxonomy.py"
OUTPUT = BASE / "results" / "qwen_chapter_v2_results.csv"

# Read the full chapter lists from the existing app.
tree = ast.parse(APP.read_text(encoding="utf-8"))

CHAPTERS = None

for node in tree.body:
    if isinstance(node, ast.Assign):
        for target in node.targets:
            if isinstance(target, ast.Name) and target.id == "CHAPTERS":
                CHAPTERS = ast.literal_eval(node.value)

if CHAPTERS is None:
    raise RuntimeError("CHAPTERS not found in app")

with open(DATA, newline="", encoding="utf-8-sig") as f:
    rows = list(csv.DictReader(f))

results = []

for i, row in enumerate(rows, 1):
    subject = row["subject"]
    question = row["question"]
    expected = row["expected_chapter"]

    labels = CHAPTERS[subject]

    numbered = "\n".join(
        f"{j}. {chapter}"
        for j, chapter in enumerate(labels)
    )

    prompt = f"""
You are an educational chapter classifier.

Subject: {subject}

Select the single BEST chapter for this question.

Available chapters:
{numbered}

Question:
{question}

Return ONLY a JSON object containing the chapter number.

Example:
{{"chapter_id": 0}}

Do not include the chapter name or any explanation.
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
        result = json.loads(response.json()["response"])

        chapter_id = result["chapter_id"]

        # Accept only integer chapter IDs.
        if (
            type(chapter_id) is int
            and 0 <= chapter_id < len(labels)
        ):
            prediction = labels[chapter_id]
        else:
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
print("QWEN V2 EVALUATION RESULTS")
print("=" * 45)

for subject, labels in CHAPTERS.items():
    subset = [
        r for r in results
        if r["subject"] == subject
    ]

    if not subset:
        continue

    actual = [r["expected_chapter"] for r in subset]
    predicted = [r["predicted_chapter"] for r in subset]

    accuracy = accuracy_score(actual, predicted)

    # Macro F1 over the five tested chapters,
    # so comparisons are easier to interpret.
    tested_labels = sorted(set(actual))

    macro_f1 = f1_score(
        actual,
        predicted,
        labels=tested_labels,
        average="macro",
        zero_division=0,
    )

    print(f"\n{subject}")
    print(f"Accuracy: {accuracy:.2%}")
    print(f"Macro F1 (tested chapters): {macro_f1:.4f}")

overall_accuracy = accuracy_score(
    [r["expected_chapter"] for r in results],
    [r["predicted_chapter"] for r in results],
)

print(f"\nOverall accuracy: {overall_accuracy:.2%}")
print(f"\nSaved results to: {OUTPUT}")
