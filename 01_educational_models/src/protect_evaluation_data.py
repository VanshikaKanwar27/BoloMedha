
import csv
import hashlib
from pathlib import Path

BASE = Path(__file__).resolve().parent.parent
DATA = BASE / "data"
OUTPUT = DATA / "expanded" / "protected_evaluation_questions.csv"

FILES = [
    DATA / "jee/topic/clean/splits/mathematics/validation.csv",
    DATA / "jee/topic/clean/splits/mathematics/test.csv",
    DATA / "jee/topic/clean/physics_v2/validation.csv",
    DATA / "jee/topic/clean/physics_v2/test.csv",
    DATA / "jee/difficulty_splits/validation.csv",
    DATA / "jee/difficulty_splits/test.csv",
    DATA / "mmlu/classifier_splits/validation.csv",
    DATA / "mmlu/classifier_splits/test.csv",
]
FILES.extend(sorted((DATA / "evaluation").rglob("*.csv")))

def normalize(text):
    return " ".join(text.casefold().split())

protected = {}

for path in FILES:
    if not path.exists():
        raise FileNotFoundError(
            f"Required evaluation file missing: {path}"
        )

    with open(path, encoding="utf-8-sig", newline="") as f:
        rows = list(csv.DictReader(f))

    for row in rows:
        question = row.get("question", "").strip()

        if not question:
            continue

        normalized = normalize(question)
        question_hash = hashlib.sha256(
            normalized.encode("utf-8")
        ).hexdigest()

        if question_hash not in protected:
            protected[question_hash] = {
                "question_hash": question_hash,
                "question": question,
                "evaluation_sources": set(),
            }

        protected[question_hash]["evaluation_sources"].add(
            str(path.relative_to(DATA))
        )

OUTPUT.parent.mkdir(parents=True, exist_ok=True)

with open(OUTPUT, "w", encoding="utf-8", newline="") as f:
    writer = csv.writer(f)
    writer.writerow([
        "question_hash",
        "question",
        "evaluation_sources",
    ])

    for item in protected.values():
        writer.writerow([
            item["question_hash"],
            item["question"],
            "; ".join(sorted(item["evaluation_sources"])),
        ])

print("=" * 55)
print("ROBOVAANI EVALUATION PROTECTION")
print("=" * 55)
print("Evaluation files checked:", len(FILES))
print("Unique protected questions:", len(protected))
print("Saved to:", OUTPUT)
print("Master dataset was not modified.")
