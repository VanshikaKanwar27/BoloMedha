
import ast
import csv
import json
from pathlib import Path

import requests
from sklearn.metrics import accuracy_score

BASE = Path(__file__).resolve().parent.parent

DATA = BASE / "data" / "robovaani_chapter_pilot_30.csv"
APP = BASE / "src" / "chapter_taxonomy.py"
OUTPUT = BASE / "results" / "qwen_chapter_v3_results.csv"

tree = ast.parse(APP.read_text(encoding="utf-8"))

CHAPTERS = None

for node in tree.body:
    if isinstance(node, ast.Assign):
        for target in node.targets:
            if isinstance(target, ast.Name) and target.id == "CHAPTERS":
                CHAPTERS = ast.literal_eval(node.value)

if CHAPTERS is None:
    raise RuntimeError("CHAPTERS not found")

# Descriptions for chapters that were frequently confused.
# All other chapters remain available.
DESCRIPTIONS = {
    "Biology": {
        "Cell: The Unit of Life":
            "Cell structure, cell membrane, nucleus, "
            "mitochondria, ribosomes, organelles.",

        "Biomolecules":
            "Proteins, amino acids, carbohydrates, "
            "lipids, enzymes, nucleic acids.",

        "Cell Cycle and Cell Division":
            "Mitosis, meiosis, interphase, "
            "chromosomes, cell division.",

        "Photosynthesis in Higher Plants":
            "Chlorophyll, light reactions, "
            "Calvin cycle, photosynthesis.",

        "Body Fluids and Circulation":
            "Blood, plasma, heart, arteries, "
            "veins, cardiac cycle.",
    },
    "Chemistry": {
        "Thermodynamics":
            "Enthalpy, entropy, heat, energy, "
            "Gibbs free energy.",

        "Electrochemistry":
            "Electrochemical cells, electrodes, "
            "electrolysis, cell potential.",

        "Chemical Bonding and Molecular Structure":
            "Ionic bonds, covalent bonds, "
            "Lewis structures, molecular geometry.",
    },
    "Computer Science": {
        "Python Programming":
            "Python syntax and basic programming concepts.",

        "Lists and Tuples":
            "Python lists, tuples, indexing, slicing.",

        "Functions":
            "Defining functions, arguments, parameters, "
            "return values.",

        "SQL":
            "SELECT, INSERT, UPDATE, DELETE, SQL queries.",

        "Computer Networks":
            "IP addresses, protocols, routers, network topology.",
    },
}

with open(DATA, newline="", encoding="utf-8-sig") as f:
    rows = list(csv.DictReader(f))

results = []

for i, row in enumerate(rows, 1):
    subject = row["subject"]
    expected = row["expected_chapter"]
    question = row["question"]

    labels = CHAPTERS[subject]

    chapter_info = "\n".join(
        f"- {chapter}: "
        f"{DESCRIPTIONS.get(subject, {}).get(chapter, 'General chapter')}"
        for chapter in labels
    )

    prompt = f"""
You are a careful educational chapter classifier.

Choose the single most relevant chapter based on
the main concept tested by the question.

Subject: {subject}

Available chapters and descriptions:
{chapter_info}

Question:
{question}

Return ONLY JSON with the exact chapter name:
{{"chapter": "chapter name"}}

The chapter must be copied exactly from the list.
Do not invent a new chapter.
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
        )["chapter"]

        if prediction not in labels:
            prediction = "INVALID_LABEL"

    except Exception as error:
        print(f"Error on question {i}: {error}")

    results.append({
        "subject": subject,
        "question": question,
        "expected_chapter": expected,
        "predicted_chapter": prediction,
        "correct": prediction == expected,
    })

    print(
        f"{i}/30 | {subject} | "
        f"Expected: {expected} | "
        f"Predicted: {prediction}"
    )

OUTPUT.parent.mkdir(parents=True, exist_ok=True)

with open(OUTPUT, "w", newline="", encoding="utf-8") as f:
    writer = csv.DictWriter(
        f,
        fieldnames=list(results[0].keys()),
    )
    writer.writeheader()
    writer.writerows(results)

print("\nQWEN V3 EVALUATION RESULTS")

for subject in CHAPTERS:
    subset = [
        r for r in results
        if r["subject"] == subject
    ]

    actual = [r["expected_chapter"] for r in subset]
    predicted = [r["predicted_chapter"] for r in subset]

    print(
        f"{subject}: "
        f"{accuracy_score(actual, predicted):.2%}"
    )

print(
    "Overall:",
    f"{accuracy_score([r['expected_chapter'] for r in results], [r['predicted_chapter'] for r in results]):.2%}"
)

print(f"\nSaved to: {OUTPUT}")
