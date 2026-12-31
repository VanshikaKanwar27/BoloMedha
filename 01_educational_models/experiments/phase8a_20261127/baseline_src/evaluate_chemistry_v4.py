
import ast
import csv
import json
from pathlib import Path

import requests
from sklearn.metrics import accuracy_score

BASE = Path(__file__).resolve().parent.parent
DATA = BASE / "data" / "robovaani_chapter_pilot_30.csv"
APP = BASE / "src" / "chapter_taxonomy.py"
OUTPUT = BASE / "results" / "chemistry_v4_results.csv"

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

with DATA.open(newline="", encoding="utf-8-sig") as f:
    rows = [
        row for row in csv.DictReader(f)
        if row["subject"].strip() == "Chemistry"
    ]

if not rows:
    raise RuntimeError("No Chemistry questions found")

chapter_info = "\n".join(
    f"- {chapter}: "
    f"{DESCRIPTIONS.get(chapter, 'Other chemistry concepts')}"
    for chapter in labels
)

results = []

for i, row in enumerate(rows, 1):
    question = row["question"]
    expected = row["expected_chapter"]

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
        print(f"Question {i} error: {error}")

    results.append({
        "question": question,
        "expected_chapter": expected,
        "predicted_chapter": prediction,
        "correct": prediction == expected,
    })

    print(
        f"[{i}/{len(rows)}] "
        f"Expected: {expected} | "
        f"Predicted: {prediction}"
    )

OUTPUT.parent.mkdir(parents=True, exist_ok=True)

with OUTPUT.open("w", newline="", encoding="utf-8") as f:
    writer = csv.DictWriter(
        f, fieldnames=list(results[0].keys())
    )
    writer.writeheader()
    writer.writerows(results)

accuracy = accuracy_score(
    [r["expected_chapter"] for r in results],
    [r["predicted_chapter"] for r in results],
)

print("\nCHEMISTRY V4 PILOT RESULTS")
print(f"Questions: {len(results)}")
print(f"Accuracy: {accuracy:.2%}")
print(f"Saved to: {OUTPUT}")
print("Note: Pilot data is not an independent test set.")
