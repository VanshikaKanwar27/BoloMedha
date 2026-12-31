
import csv
import json
import urllib.request
from pathlib import Path

BASE = Path(__file__).resolve().parent.parent

SOURCE = (
    BASE / "data" / "expanded" / "external_sources"
    / "neet_biology_resolved.csv"
)

OUTPUT = (
    BASE / "data" / "expanded" / "external_sources"
    / "neet_biology_chapter_pilot_v2.csv"
)

MODEL = "qwen2.5:1.5b"

# Test different questions, not the original 10.
START = 10
LIMIT = 10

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


def predict_chapter(question):

    chapter_guidance = """
CHAPTER GUIDANCE:

Anatomy of Flowering Plants:
Plant tissues, vascular bundles, cambium, dicot stems,
monocot stems, secondary growth, Casparian strip,
endodermis, xylem and phloem.

Structural Organisation in Animals:
Cockroach anatomy, frog anatomy, insect structures,
spiracles, tracheae, Malpighian tubules, frog heart.

Animal Kingdom:
Animal classification, animal phyla, echinoderms,
water vascular system, chordates, non-chordates.

Plant Growth and Development:
Plant hormones, auxin, gibberellin, abscisic acid,
seed dormancy, germination, photoperiodism.

Excretory Products and Their Elimination:
Human kidney, nephron, urine formation,
dialysis, osmoregulation.

Respiration in Plants:
Glycolysis, Krebs cycle, electron transport chain,
fermentation, cellular respiration.

Plant Kingdom:
Algae, bryophytes, pteridophytes, gymnosperms,
classification of plant groups.

Body Fluids and Circulation:
Human blood, human heart, cardiac cycle,
blood vessels, circulation.

Breathing and Exchange of Gases:
Human lungs, alveoli, breathing mechanism,
oxygen transport, carbon dioxide transport.

Cell: The Unit of Life:
Cell organelles, mitochondria, ribosomes,
nucleus, cell membrane.

Biomolecules:
Proteins, enzymes, carbohydrates, lipids,
nucleic acids.

Principles of Inheritance and Variation:
Mendelian genetics, alleles, dominant and recessive
traits, inheritance patterns.

Molecular Basis of Inheritance:
DNA replication, transcription, translation,
genetic code, gene expression.

Sexual Reproduction in Flowering Plants:
Pollination, fertilisation, embryo sac,
endosperm, seed formation.

Human Reproduction:
Human reproductive organs, gametogenesis,
menstrual cycle, fertilisation.

Evolution:
Natural selection, speciation, Darwin,
evolutionary relationships.

Ecosystem:
Food chains, food webs, energy flow,
ecological pyramids.

Biodiversity and Conservation:
Species diversity, extinction, conservation,
biodiversity hotspots.

For all remaining chapters, use their biological meaning.
"""

    prompt = f"""
You are an expert NCERT Class 11 and 12 Biology teacher.

TASK:
Identify the ONE NCERT Biology chapter that best matches
the MAIN CONCEPT tested by the question.

IMPORTANT:
- Classify by scientific concept, not just keywords.
- Do not choose Plant Kingdom just because a plant is mentioned.
- Do not choose Respiration in Plants for insect respiration.
- Prefer the most specific relevant chapter.
- Use only chapter names from the allowed list.
- If none fits, choose UNKNOWN.

{chapter_guidance}

ALLOWED CHAPTERS:
{json.dumps(CHAPTERS, ensure_ascii=False)}

EXAMPLES:

Question: Which tissue causes secondary growth in dicot stems?
Chapter: Anatomy of Flowering Plants

Question: In cockroach, respiration occurs through which openings?
Chapter: Structural Organisation in Animals

Question: Which hormone breaks seed dormancy?
Chapter: Plant Growth and Development

Question: Which phylum possesses a water vascular system?
Chapter: Animal Kingdom

Question: The Casparian strip occurs in which plant tissue?
Chapter: Anatomy of Flowering Plants

QUESTION TO CLASSIFY:
{question}

Return ONLY valid JSON:
{{"chapter": "exact chapter name"}}

If no chapter fits:
{{"chapter": "UNKNOWN"}}
"""

    payload = json.dumps({
        "model": MODEL,
        "prompt": prompt,
        "stream": False,
        "format": "json",
        "options": {
            "temperature": 0,
            "num_predict": 100
        }
    }).encode("utf-8")

    request = urllib.request.Request(
        "http://localhost:11434/api/generate",
        data=payload,
        headers={"Content-Type": "application/json"},
        method="POST"
    )

    with urllib.request.urlopen(
        request,
        timeout=180
    ) as response:
        result = json.load(response)

    prediction = json.loads(result["response"])
    chapter = prediction.get("chapter", "UNKNOWN")

    if chapter not in CHAPTERS:
        return "UNKNOWN"

    return chapter


def main():

    with open(
        SOURCE,
        encoding="utf-8-sig",
        newline=""
    ) as f:
        rows = list(csv.DictReader(f))

    if not rows:
        print("ERROR: Biology dataset is empty.")
        return

    pilot = rows[START:START + LIMIT]

    output_rows = []

    print("=" * 55)
    print("ROBOVAANI NCERT BIOLOGY CHAPTER PILOT V2")
    print("=" * 55)
    print("Model:", MODEL)
    print("Questions:", len(pilot))
    print("Dataset positions:", START + 1, "to", START + len(pilot))

    for index, row in enumerate(pilot, start=1):

        question = row["question"]

        try:
            chapter = predict_chapter(question)

        except Exception as error:
            chapter = "UNKNOWN"
            print("Prediction error:", error)

        result = dict(row)
        result["predicted_chapter"] = chapter
        result["prediction_model"] = MODEL
        result["chapter_review_status"] = "pending"

        output_rows.append(result)

        print(f"\n[{index}/{len(pilot)}]")
        print("Question:", question[:200])
        print("Predicted chapter:", chapter)

    columns = list(rows[0].keys()) + [
        "predicted_chapter",
        "prediction_model",
        "chapter_review_status",
    ]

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
        writer.writerows(output_rows)

    print("\n" + "=" * 55)
    print("Pilot questions processed:", len(output_rows))
    print("Results saved to:", OUTPUT)
    print("All chapter predictions require review.")
    print("Original files unchanged.")


if __name__ == "__main__":
    main()
