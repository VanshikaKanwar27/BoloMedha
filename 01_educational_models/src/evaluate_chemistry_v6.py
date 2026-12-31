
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
OUTPUT = BASE / "results" / "chemistry_v6_development_results.csv"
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
    "Some Basic Concepts of Chemistry":
        "Mole concept, molar mass, stoichiometry, chemical equations, "
        "limiting reagents, percentage composition and quantitative calculations.",

    "Structure of Atom":
        "Atomic models, photons, atomic spectra, Bohr model, "
        "quantum numbers, orbitals, electronic configuration.",

    "Classification of Elements and Periodicity":
        "Periodic table, periodic trends, atomic radius, "
        "ionization energy, electron affinity and electronegativity.",

    "Chemical Bonding and Molecular Structure":
        "Ionic and covalent bonds, hybridization, sigma and pi bonds, "
        "VSEPR, molecular geometry, Lewis structures and bond order.",

    "Thermodynamics":
        "Heat, work, internal energy, enthalpy, entropy, "
        "Gibbs free energy, calorimetry and spontaneity.",

    "Equilibrium":
        "Chemical equilibrium, equilibrium constants Kc and Kp, "
        "Le Chatelier principle, pH, buffers, acids and bases, "
        "ionic equilibrium and solubility product.",

    "Redox Reactions":
        "Oxidation and reduction, oxidation numbers, "
        "oxidizing agents, reducing agents and balancing redox equations.",

    "Organic Chemistry: Basic Principles":
        "IUPAC nomenclature, organic reaction mechanisms, "
        "inductive effects, resonance, isomerism, carbocations and carbanions.",

    "Hydrocarbons":
        "Alkanes, alkenes, alkynes, aromatic hydrocarbons, "
        "their preparation, reactions and properties.",

    "Solutions":
        "Concentration, molarity, molality, Raoult law, "
        "colligative properties and osmotic pressure.",

    "Electrochemistry":
        "Electrochemical cells, electrode potentials, Nernst equation, "
        "electrolysis, Faraday laws, conductivity and molar conductivity.",

    "Chemical Kinetics":
        "Reaction rates, rate laws, reaction order, rate constants, "
        "half-life, activation energy and Arrhenius equation.",

    "Coordination Compounds":
        "Coordination complexes, ligands, coordination number, "
        "crystal field theory, magnetic properties and isomerism.",

    "Haloalkanes and Haloarenes":
        "Alkyl halides, aryl halides, nucleophilic substitution, "
        "SN1, SN2 and reactions of haloalkanes and haloarenes.",

    "Alcohols, Phenols and Ethers":
        "Alcohols, phenols, ethers, their preparation, "
        "oxidation, dehydration, acidity and characteristic reactions.",

    "Aldehydes, Ketones and Carboxylic Acids":
        "Carbonyl compounds, aldehydes, ketones, carboxylic acids, "
        "nucleophilic addition, oxidation and reduction.",

    "Amines":
        "Primary, secondary and tertiary amines, basicity, "
        "diazonium salts and reactions of nitrogen compounds.",

    "Biomolecules":
        "Carbohydrates, proteins, amino acids, peptides, "
        "enzymes, vitamins, nucleic acids and biological molecules.",
}

with DATA.open(newline="", encoding="utf-8-sig") as f:
    all_rows = list(csv.DictReader(f))

rows = [
    row for row in all_rows
    if row["chapter_label_correct"].strip().lower() == "yes"
    and row["question_text_complete"].strip().lower() == "yes"
]

if not rows:
    raise RuntimeError("No approved questions found")

chapter_info = "\n".join(
    f"- {chapter}: {DESCRIPTIONS[chapter]}"
    for chapter in labels
)

results = []

print("\nCHEMISTRY V5 DEVELOPMENT TEST")
print("Questions:", len(rows))

for i, row in enumerate(rows, 1):
    question = row["question"]
    expected = row["chapter_candidate"]


    prompt = f"""
You are a Chemistry chapter classifier for CBSE and JEE.

Choose exactly ONE chapter based on the MAIN scientific
concept needed to solve the question.

Available chapters:
{chapter_info}

Classification principles:
- Classify by the scientific concept, not by the presence
  of numbers, units, formulas or calculation steps.
- Mole quantities do not automatically mean Some Basic
  Concepts of Chemistry.
- Energy values do not automatically mean Thermodynamics.
- Orbitals do not automatically mean Structure of Atom.
- Pressure values do not automatically mean Equilibrium.

Chapter distinctions:
- Chemical Bonding: hybridization, sigma/pi overlap,
  molecular shapes, bonds and coordination of atoms.
- Structure of Atom: atomic energy levels, Bohr model,
  quantum numbers, electronic transitions and spectra.
- Redox Reactions: oxidation states, disproportionation,
  oxidation and reduction reactions.
- Electrochemistry: electrode potential, electrolysis,
  conductivity, Faraday laws and electrical work.
- Chemical Kinetics: reaction order, rate constant,
  reaction rates and half-life.
- Thermodynamics: enthalpy, entropy, heat and spontaneity.
- Equilibrium: equilibrium constants, pH and buffers.
- Some Basic Concepts of Chemistry: stoichiometry,
  molar mass, empirical formula and limiting reagents.
- Biomolecules: peptides, proteins, amino acids,
  carbohydrates and nucleic acids.

When concepts overlap, choose the chapter containing
the principle that directly answers what is being asked.

Question:
{question}

Return only JSON:
{{"chapter": "exact chapter name"}}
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

OUTPUT.parent.mkdir(parents=True, exist_ok=True)

with OUTPUT.open("w", newline="", encoding="utf-8") as f:
    writer = csv.DictWriter(f, fieldnames=list(results[0].keys()))
    writer.writeheader()
    writer.writerows(results)

valid = [
    r for r in results
    if r["predicted_chapter"] != "ERROR"
]

print("\nCHEMISTRY V5 RESULTS")
print("Total questions:", len(results))
print("Execution errors:", len(results) - len(valid))

if valid:
    correct = sum(r["correct"] for r in valid)
    accuracy = accuracy_score(
        [r["expected_chapter"] for r in valid],
        [r["predicted_chapter"] for r in valid],
    )

    print("Correct:", correct)
    print(f"Accuracy: {accuracy:.2%}")

    print("\nINCORRECT PREDICTIONS:")
    for r in valid:
        if not r["correct"]:
            print(
                f"ID {r['review_id']}: "
                f"Expected={r['expected_chapter']} | "
                f"Predicted={r['predicted_chapter']}"
            )
else:
    print("Accuracy unavailable")

print("\nSaved to:", OUTPUT)
print("Development comparison only, not an independent benchmark.")
