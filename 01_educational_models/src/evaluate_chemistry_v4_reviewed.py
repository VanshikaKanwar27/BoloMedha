
import ast
import csv
import json
from pathlib import Path

import requests
from sklearn.metrics import accuracy_score

BASE = Path(__file__).resolve().parent.parent

DATA = (
    BASE / "data" / "expanded" / "chemistry"
    / "chemistry_v4_reviewed_suggestions.csv"
)

APP = BASE / "src" / "chapter_taxonomy.py"

OUTPUT = (
    BASE / "results"
    / "chemistry_v4_reviewed_results.csv"
)

# Load available chapters from the existing app.
tree = ast.parse(APP.read_text(encoding="utf-8"))

CHAPTERS = None

for node in tree.body:
    if isinstance(node, ast.Assign):
        for target in node.targets:
            if isinstance(target, ast.Name) and target.id == "CHAPTERS":
                CHAPTERS = ast.literal_eval(node.value)

if CHAPTERS is None:
    raise RuntimeError("CHAPTERS not found")

labels = CHAPTERS["Chemistry"]

# Keep the exact V4 chapter descriptions.
DESCRIPTIONS = {
    "Structure of Atom":
        "Atomic models, electrons, protons, neutrons, "
        "orbitals, quantum numbers, electronic configuration.",
    "Chemical Bonding and Molecular Structure":
        "Ionic and covalent bonds, VSEPR, hybridization, "
        "Lewis structures, molecular geometry.",
    "Thermodynamics":
        "Heat, work, internal energy, enthalpy, entropy, "
        "Gibbs free energy and spontaneity.",
    "Equilibrium":
        "Chemical equilibrium, equilibrium constant, "
        "Le Chatelier principle, pH, acids and bases, "
        "ionic equilibrium.",
    "Electrochemistry":
        "Galvanic cells, electrolysis, electrodes, "
        "Nernst equation, cell potential and conductivity.",
}

# Load only confirmed, complete questions.
with DATA.open(newline="", encoding="utf-8-sig") as f:
    all_rows = list(csv.DictReader(f))

rows = [
    row for row in all_rows
    if row["chapter_label_correct"].strip().lower() == "yes"
    and row["question_text_complete"].strip().lower() == "yes"
]

if not rows:
    raise RuntimeError("No approved Chemistry questions found")

print("CHEMISTRY V4 REVIEWED EVALUATION")
print("Total reviewed questions:", len(all_rows))
print("Approved questions:", len(rows))

chapter_info = "\n".join(
    f"- {chapter}: "
    f"{DESCRIPTIONS.get(chapter, 'Other chemistry concepts')}"
    for chapter in labels
)

results = []

for i, row in enumerate(rows, 1):
    question = row["question"]
    expected = row["chapter_candidate"]

    # Same prompt as Chemistry V4 pilot.
    prompt = f"""
You classify Chemistry questions into educational chapters.

Choose the chapter that teaches the MAIN concept
needed to answer the question.

Available chapters:
{chapter_info}

Important distinctions:
- Equilibrium: equilibrium constants, pH, acids and bases.
- Thermodynamics: heat, entropy, enthalpy and Gibbs energy.
- Electrochemistry: electrodes, cells and electrolysis.
- Structure of Atom: orbitals and atomic structure.
- Chemical Bonding: molecular bonds and geometry.

Question:
{question}

Return only JSON:
{{"chapter": "exact chapter name"}}

Choose only from the available chapter names.
"""

    prediction = "ERROR"
    error_message = ""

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
        ).get("chapter", "INVALID_LABEL")

        if prediction not in labels:
            prediction = "INVALID_LABEL"

    except Exception as error:
        error_message = str(error)
        print(f"Question {i} error: {error}")

    results.append({
        "review_id": row["review_id"],
        "question": question,
        "expected_chapter": expected,
        "predicted_chapter": prediction,
        "correct": prediction == expected,
        "error": error_message,
    })

    print(
        f"[{i}/{len(rows)}] "
        f"Expected: {expected} | "
        f"Predicted: {prediction}"
    )

# Save all results.
OUTPUT.parent.mkdir(parents=True, exist_ok=True)

with OUTPUT.open("w", newline="", encoding="utf-8") as f:
    writer = csv.DictWriter(
        f,
        fieldnames=list(results[0].keys())
    )
    writer.writeheader()
    writer.writerows(results)

# Separate successful predictions from execution failures.
valid = [
    r for r in results
    if r["predicted_chapter"] != "ERROR"
]

errors = len(results) - len(valid)

print("\nCHEMISTRY V4 REVIEWED RESULTS")
print("Total questions:", len(results))
print("Successful model responses:", len(valid))
print("Execution errors:", errors)

if valid:
    accuracy = accuracy_score(
        [r["expected_chapter"] for r in valid],
        [r["predicted_chapter"] for r in valid],
    )

    correct = sum(r["correct"] for r in valid)

    print("Correct predictions:", correct)
    print(f"Accuracy: {accuracy:.2%}")

    print("\nINCORRECT PREDICTIONS:")

    mistakes = [r for r in valid if not r["correct"]]

    if not mistakes:
        print("None")
    else:
        for r in mistakes:
            print(
                f"ID {r['review_id']}: "
                f"Expected={r['expected_chapter']} | "
                f"Predicted={r['predicted_chapter']}"
            )
else:
    print("No valid model responses. Accuracy unavailable.")

print("\nSaved to:", OUTPUT)
print("Note: Preliminary reviewed-sample evaluation.")
