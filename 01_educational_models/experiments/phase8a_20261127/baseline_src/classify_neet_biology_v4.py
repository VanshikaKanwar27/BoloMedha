
import csv
import json
import urllib.request
from pathlib import Path

# ==========================================
# PROJECT SETTINGS
# ==========================================

BASE = Path(__file__).resolve().parent.parent

DATA_FOLDER = (
    BASE / "data" / "expanded" / "external_sources"
)

SOURCE = DATA_FOLDER / "neet_biology_resolved.csv"

OUTPUT = DATA_FOLDER / "neet_biology_chapter_pilot_v4.csv"

MODEL = "qwen2.5:1.5b"

# Same 50 questions as V3
START = 20
LIMIT = 50

OLLAMA_URL = "http://localhost:11434/api/generate"


# ==========================================
# NEET UNIT TO NCERT CHAPTER MAPPING
#
# Working taxonomy for experimentation.
# Verify against current NCERT and NEET
# syllabus before approving training labels.
# ==========================================

UNIT_CHAPTERS = {
    "Diversity in Living World": [
        "The Living World",
        "Biological Classification",
        "Plant Kingdom",
        "Animal Kingdom",
    ],

    "Structural Organisation in Animals and Plants": [
        "Morphology of Flowering Plants",
        "Anatomy of Flowering Plants",
        "Structural Organisation in Animals",
    ],

    "Cell Structure and Function": [
        "Cell: The Unit of Life",
        "Biomolecules",
        "Cell Cycle and Cell Division",
    ],

    "Plant Physiology": [
        "Photosynthesis in Higher Plants",
        "Respiration in Plants",
        "Plant Growth and Development",
    ],

    "Human Physiology": [
        "Breathing and Exchange of Gases",
        "Body Fluids and Circulation",
        "Excretory Products and Their Elimination",
        "Locomotion and Movement",
        "Neural Control and Coordination",
        "Chemical Coordination and Integration",
    ],

    "Reproduction": [
        "Sexual Reproduction in Flowering Plants",
        "Human Reproduction",
        "Reproductive Health",
    ],

    "Genetics and Evolution": [
        "Principles of Inheritance and Variation",
        "Molecular Basis of Inheritance",
        "Evolution",
    ],

    "Biology and Human Welfare": [
        "Human Health and Disease",
        "Microbes in Human Welfare",
    ],

    "Biotechnology and Its Applications": [
        "Biotechnology: Principles and Processes",
        "Biotechnology and Its Applications",
    ],

    "Ecology and Environment": [
        "Organisms and Populations",
        "Ecosystem",
        "Biodiversity and Conservation",
    ],
}

UNITS = list(UNIT_CHAPTERS.keys())


# ==========================================
# FEW-SHOT GUIDANCE
# ==========================================

UNIT_EXAMPLES = """
Examples of NEET unit classification:

- Sporophyte dependent on gametophyte:
  Diversity in Living World

- Characteristic feature of mammals:
  Diversity in Living World

- Dicot stem vascular bundles:
  Structural Organisation in Animals and Plants

- Companion cells in phloem:
  Structural Organisation in Animals and Plants

- Cockroach Malpighian tubules:
  Structural Organisation in Animals and Plants

- Seed dormancy and abscisic acid:
  Plant Physiology

- C4 photosynthesis:
  Plant Physiology

- Human nephron and glucose reabsorption:
  Human Physiology

- Tadpole metamorphosis and thyroid hormone:
  Human Physiology

- Human male reproductive system:
  Reproduction

- DNA replication and transcription:
  Genetics and Evolution

- Food chains and ecological pyramids:
  Ecology and Environment

Important:
Animal classification belongs to Diversity in Living World,
not Genetics and Evolution.

A question about an insect's organs generally belongs to
Structural Organisation in Animals and Plants.

Classify the main concept, not just keywords.
"""

CHAPTER_EXAMPLES = """
Examples of chapter classification:

- Bryophyte sporophyte:
  Plant Kingdom

- Mammalian characteristics:
  Animal Kingdom

- Dicot stem anatomy:
  Anatomy of Flowering Plants

- Companion cells and phloem:
  Anatomy of Flowering Plants

- Cockroach excretion:
  Structural Organisation in Animals

- Abscisic acid and seed dormancy:
  Plant Growth and Development

- C4 plants and photosynthesis:
  Photosynthesis in Higher Plants

- Glucose reabsorption in nephron:
  Excretory Products and Their Elimination

- Thyroid hormone:
  Chemical Coordination and Integration

- Human reproductive organs:
  Human Reproduction

- Flower placentation:
  Morphology of Flowering Plants

- DNA transcription:
  Molecular Basis of Inheritance

If the question does not match an available chapter,
return UNKNOWN.
"""


# ==========================================
# OLLAMA FUNCTION
# ==========================================

def ask_ollama(prompt):

    payload = {
        "model": MODEL,
        "prompt": prompt,
        "stream": False,
        "format": "json",
        "options": {
            "temperature": 0,
            "num_predict": 120,
        },
    }

    request = urllib.request.Request(
        OLLAMA_URL,
        data=json.dumps(payload).encode("utf-8"),
        headers={
            "Content-Type": "application/json"
        },
        method="POST",
    )

    with urllib.request.urlopen(
        request,
        timeout=180
    ) as response:
        result = json.load(response)

    return json.loads(result["response"])


# ==========================================
# STAGE 1: NEET UNIT
# ==========================================

def predict_unit(question, choices):

    prompt = f"""
You are a NEET Biology syllabus classifier.

Choose the ONE best NEET unit.

Allowed units:
{json.dumps(UNITS)}

Guidance:
{UNIT_EXAMPLES}

Question:
{question}

Options:
{choices}

Return ONLY JSON:
{{"neet_unit": "exact unit name or UNKNOWN"}}
"""

    result = ask_ollama(prompt)

    unit = result.get("neet_unit", "UNKNOWN")

    if unit not in UNITS:
        return "UNKNOWN"

    return unit


# ==========================================
# STAGE 2: NCERT CHAPTER
# ==========================================

def predict_chapter(question, choices, unit):

    if unit == "UNKNOWN":
        return "UNKNOWN"

    chapters = UNIT_CHAPTERS[unit]

    prompt = f"""
You are an NCERT Biology chapter classifier.

The NEET unit is:
{unit}

Choose the ONE best NCERT chapter.

Allowed chapters:
{json.dumps(chapters)}

Guidance:
{CHAPTER_EXAMPLES}

Question:
{question}

Options:
{choices}

Return ONLY JSON:
{{"chapter": "exact chapter name or UNKNOWN"}}
"""

    result = ask_ollama(prompt)

    chapter = result.get("chapter", "UNKNOWN")

    if chapter not in chapters:
        return "UNKNOWN"

    return chapter


# ==========================================
# MAIN PROGRAM
# ==========================================

def main():

    print("=" * 55)
    print("ROBOVAANI BIOLOGY CLASSIFIER V4")
    print("TWO-STAGE CLASSIFICATION")
    print("=" * 55)

    if not SOURCE.exists():
        print("ERROR: Source CSV not found")
        print(SOURCE)
        return

    with open(
        SOURCE,
        encoding="utf-8-sig",
        newline=""
    ) as f:
        rows = list(csv.DictReader(f))

    pilot = rows[START:START + LIMIT]

    if not pilot:
        print("ERROR: No questions found")
        return

    results = []

    print("Model:", MODEL)
    print("Total source questions:", len(rows))
    print("Questions in pilot:", len(pilot))

    for index, row in enumerate(pilot, 1):

        question = row.get("question", "")
        choices = row.get("choices", "")

        unit = "UNKNOWN"
        chapter = "UNKNOWN"
        error_message = ""

        try:
            unit = predict_unit(question, choices)

            chapter = predict_chapter(
                question,
                choices,
                unit
            )

        except Exception as error:
            error_message = str(error)

        updated = dict(row)

        updated["predicted_neet_unit"] = unit
        updated["predicted_chapter"] = chapter
        updated["prediction_model"] = MODEL
        updated["classifier_version"] = "v4"
        updated["chapter_review_status"] = "pending"
        updated["prediction_error"] = error_message

        results.append(updated)

        print(f"\n[{index}/{len(pilot)}]")
        print("Question:", question[:140])
        print("NEET unit:", unit)
        print("NCERT chapter:", chapter)

        if error_message:
            print("Error:", error_message)

    extra_columns = [
        "predicted_neet_unit",
        "predicted_chapter",
        "prediction_model",
        "classifier_version",
        "chapter_review_status",
        "prediction_error",
    ]

    columns = list(rows[0].keys()) + [
        column for column in extra_columns
        if column not in rows[0]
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
    print("V4 CLASSIFICATION COMPLETED")
    print("=" * 55)

    print("Processed:", len(results))
    print("Saved to:", OUTPUT)
    print("Original dataset unchanged.")
    print("Predictions require manual review.")


if __name__ == "__main__":
    main()
