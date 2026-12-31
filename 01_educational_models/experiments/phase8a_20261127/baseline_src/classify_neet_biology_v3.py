
import csv
import json
import urllib.request
from pathlib import Path

# ==========================================
# PROJECT PATHS
# ==========================================

BASE = Path(__file__).resolve().parent.parent

FOLDER = (
    BASE / "data" / "expanded" / "external_sources"
)

SOURCE = FOLDER / "neet_biology_resolved.csv"

OUTPUT = FOLDER / "neet_biology_chapter_pilot_v3.csv"

MODEL = "qwen2.5:1.5b"

# Test questions 21 to 70
START = 20
LIMIT = 50


# ==========================================
# NCERT BIOLOGY CHAPTERS
# Working vocabulary, pending syllabus check
# ==========================================

CHAPTERS = [
    "The Living World",
    "Biological Classification",
    "Plant Kingdom",
    "Animal Kingdom",
    "Morphology of Flowering Plants",
    "Anatomy of Flowering Plants",
    "Structural Organisation in Animals",
    "Cell: The Unit of Life",
    "Biomolecules",
    "Cell Cycle and Cell Division",
    "Photosynthesis in Higher Plants",
    "Respiration in Plants",
    "Plant Growth and Development",
    "Breathing and Exchange of Gases",
    "Body Fluids and Circulation",
    "Excretory Products and Their Elimination",
    "Locomotion and Movement",
    "Neural Control and Coordination",
    "Chemical Coordination and Integration",
    "Sexual Reproduction in Flowering Plants",
    "Human Reproduction",
    "Reproductive Health",
    "Principles of Inheritance and Variation",
    "Molecular Basis of Inheritance",
    "Evolution",
    "Human Health and Disease",
    "Microbes in Human Welfare",
    "Biotechnology: Principles and Processes",
    "Biotechnology and Its Applications",
    "Organisms and Populations",
    "Ecosystem",
    "Biodiversity and Conservation",
]


# ==========================================
# NEET BIOLOGY UNITS
# ==========================================

NEET_UNITS = [
    "Diversity in Living World",
    "Structural Organisation in Animals and Plants",
    "Cell Structure and Function",
    "Plant Physiology",
    "Human Physiology",
    "Reproduction",
    "Genetics and Evolution",
    "Biology and Human Welfare",
    "Biotechnology and Its Applications",
    "Ecology and Environment",
]


# ==========================================
# CHAPTER CLASSIFICATION GUIDANCE
# ==========================================

GUIDANCE = """
CLASSIFICATION RULES:

1. Anatomy of Flowering Plants:
Plant tissues, cambium, vascular bundles,
dicot stems, monocot stems, secondary growth,
Casparian strip, xylem, phloem, endodermis.

2. Morphology of Flowering Plants:
Inflorescence, placentation, flower structure,
root morphology, leaf arrangement, floral formula.

3. Structural Organisation in Animals:
Cockroach anatomy, frog anatomy, spiracles,
tracheae, Malpighian tubules, frog heart.

4. Animal Kingdom:
Animal classification, phyla, echinoderms,
water vascular system, chordates, non-chordates.

5. Plant Growth and Development:
Plant hormones, auxin, gibberellin,
abscisic acid, seed dormancy, germination.

6. Plant Kingdom:
Algae, bryophytes, pteridophytes,
gymnosperms, plant classification.

7. Excretory Products and Their Elimination:
Human kidney, nephron, urine formation,
dialysis, osmoregulation.

8. Breathing and Exchange of Gases:
Human lungs, alveoli, breathing,
oxygen and carbon dioxide exchange.

9. Body Fluids and Circulation:
Human blood, heart, cardiac cycle,
blood vessels, circulation.

10. Molecular Basis of Inheritance:
DNA replication, transcription,
translation, genetic code.

11. Sexual Reproduction in Flowering Plants:
Pollination, fertilisation, embryo sac,
endosperm, seed development.

12. Cell: The Unit of Life:
Cell membrane, nucleus, mitochondria,
ribosomes, organelles.

13. Biomolecules:
Proteins, enzymes, carbohydrates,
lipids, nucleic acids.

14. Plant Physiology:
Photosynthesis and cellular respiration
belong to their corresponding chapters.

15. Digestion and Absorption:
If no listed current NCERT chapter fits,
use UNKNOWN for chapter.
Use Human Physiology as NEET unit only
when the topic fits that unit.

IMPORTANT:
Classify using the main scientific concept.
Do not choose Plant Kingdom simply because
a question mentions a plant.

If no suitable chapter exists, use UNKNOWN.
"""


# ==========================================
# PREDICTION FUNCTION
# ==========================================

def predict_chapter(question, choices):

    prompt = f"""
You are an expert NCERT Biology teacher
and NEET syllabus classifier.

Your task is to identify:

1. The best NCERT Biology chapter.
2. The corresponding NEET Biology unit.

Choose only from these lists.

NCERT CHAPTERS:
{json.dumps(CHAPTERS)}

NEET UNITS:
{json.dumps(NEET_UNITS)}

CHAPTER GUIDANCE:
{GUIDANCE}

EXAMPLES:

Question:
Which tissue causes secondary growth
in dicot stems?

Output:
{{"chapter": "Anatomy of Flowering Plants",
"neet_unit": "Structural Organisation in Animals and Plants"}}

Question:
Which hormone breaks seed dormancy?

Output:
{{"chapter": "Plant Growth and Development",
"neet_unit": "Plant Physiology"}}

Question:
Which type of placentation occurs in Dianthus?

Output:
{{"chapter": "Morphology of Flowering Plants",
"neet_unit": "Structural Organisation in Animals and Plants"}}

Question:
In cockroaches, excretion occurs through
which structures?

Output:
{{"chapter": "Structural Organisation in Animals",
"neet_unit": "Structural Organisation in Animals and Plants"}}

NOW CLASSIFY THIS QUESTION:

QUESTION:
{question}

OPTIONS:
{choices}

Return ONLY valid JSON:

{{
  "chapter": "exact chapter name or UNKNOWN",
  "neet_unit": "exact unit name or UNKNOWN"
}}
"""

    payload = {
        "model": MODEL,
        "prompt": prompt,
        "stream": False,
        "format": "json",
        "options": {
            "temperature": 0,
            "num_predict": 150
        }
    }

    request = urllib.request.Request(
        "http://localhost:11434/api/generate",
        data=json.dumps(payload).encode("utf-8"),
        headers={
            "Content-Type": "application/json"
        },
        method="POST"
    )

    with urllib.request.urlopen(
        request,
        timeout=180
    ) as response:

        result = json.load(response)

    prediction = json.loads(result["response"])

    chapter = prediction.get(
        "chapter", "UNKNOWN"
    )

    neet_unit = prediction.get(
        "neet_unit", "UNKNOWN"
    )

    if chapter not in CHAPTERS:
        chapter = "UNKNOWN"

    if neet_unit not in NEET_UNITS:
        neet_unit = "UNKNOWN"

    return chapter, neet_unit


# ==========================================
# MAIN FUNCTION
# ==========================================

def main():

    print("=" * 55)
    print("ROBOVAANI BIOLOGY CLASSIFICATION V3")
    print("=" * 55)

    if not SOURCE.exists():
        print("ERROR: Source file not found.")
        print(SOURCE)
        return

    with open(
        SOURCE,
        encoding="utf-8-sig",
        newline=""
    ) as f:

        rows = list(csv.DictReader(f))

    if not rows:
        print("ERROR: Dataset is empty.")
        return

    pilot = rows[START:START + LIMIT]

    results = []

    print("Model:", MODEL)
    print("Total source questions:", len(rows))
    print("Pilot questions:", len(pilot))
    print("Starting position:", START + 1)

    for index, row in enumerate(pilot, start=1):

        question = row["question"]
        choices = row.get("choices", "")

        error_message = ""

        try:
            chapter, neet_unit = predict_chapter(
                question, choices
            )

        except Exception as error:

            chapter = "UNKNOWN"
            neet_unit = "UNKNOWN"
            error_message = str(error)

        updated = dict(row)

        updated["predicted_chapter"] = chapter
        updated["predicted_neet_unit"] = neet_unit
        updated["prediction_model"] = MODEL
        updated["chapter_review_status"] = "pending"
        updated["prediction_error"] = error_message

        results.append(updated)

        print(f"\n[{index}/{len(pilot)}]")
        print("Question:", question[:150])
        print("NCERT chapter:", chapter)
        print("NEET unit:", neet_unit)

        if error_message:
            print("Error:", error_message)

    extra_columns = [
        "predicted_chapter",
        "predicted_neet_unit",
        "prediction_model",
        "chapter_review_status",
        "prediction_error",
    ]

    columns = list(rows[0].keys()) + [
        col for col in extra_columns
        if col not in rows[0]
    ]

    OUTPUT.parent.mkdir(
        parents=True,
        exist_ok=True
    )

    with open(
        OUTPUT,
        "w",
        encoding="utf-8",
        newline=""
    ) as f:

        writer = csv.DictWriter(
            f,
            fieldnames=columns
        )

        writer.writeheader()
        writer.writerows(results)

    print("\n" + "=" * 55)
    print("CLASSIFICATION COMPLETED")
    print("=" * 55)

    print("Processed:", len(results))
    print("Saved to:", OUTPUT)
    print("All predictions require review.")
    print("Original dataset unchanged.")


if __name__ == "__main__":
    main()
