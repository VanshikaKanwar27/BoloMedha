
import ast
import hashlib
import re
from pathlib import Path

import pandas as pd

BASE = Path(__file__).resolve().parent.parent
DATA = BASE / "data"
OUTPUT_DIR = DATA / "expanded" / "chemistry"

MAPPED = OUTPUT_DIR / "chemistry_mapped_candidates.csv"
PROTECTED = DATA / "expanded" / "protected_evaluation_questions.csv"
PILOT = DATA / "robovaani_chapter_pilot_30.csv"
APP = BASE / "src" / "chapter_taxonomy.py"

OUTPUT = OUTPUT_DIR / "chemistry_v4_evaluation_candidates.csv"
EXCLUDED = OUTPUT_DIR / "chemistry_v4_excluded.csv"

def normalize_question(text):
    return re.sub(r"\s+", " ", str(text).strip().lower())

def hash_question(text):
    return hashlib.sha256(
        normalize_question(text).encode("utf-8")
    ).hexdigest()

# Read supported Chemistry chapters.
tree = ast.parse(APP.read_text(encoding="utf-8"))

chapters = next(
    ast.literal_eval(node.value)
    for node in tree.body
    if isinstance(node, ast.Assign)
    and any(
        isinstance(target, ast.Name)
        and target.id == "CHAPTERS"
        for target in node.targets
    )
)

allowed = set(chapters["Chemistry"])

mapped = pd.read_csv(MAPPED).fillna("")
protected = pd.read_csv(PROTECTED).fillna("")
pilot = pd.read_csv(PILOT).fillna("")

pilot = pilot[pilot["subject"] == "Chemistry"]

# Recompute hashes consistently for all datasets.
protected_hashes = set(
    protected["question"].map(hash_question)
)

pilot_hashes = set(
    pilot["question"].map(hash_question)
)

mapped["question_hash"] = mapped["question"].map(hash_question)

mapped["supported_chapter"] = (
    mapped["chapter_candidate"].isin(allowed)
)

mapped["protected_overlap"] = (
    mapped["question_hash"].isin(protected_hashes)
)

mapped["pilot_overlap"] = (
    mapped["question_hash"].isin(pilot_hashes)
)

mapped["duplicate_hash"] = mapped.duplicated(
    "question_hash", keep=False
)

eligible = (
    mapped["supported_chapter"]
    & ~mapped["protected_overlap"]
    & ~mapped["pilot_overlap"]
    & ~mapped["duplicate_hash"]
)

candidates = mapped[eligible].copy()
excluded = mapped[~eligible].copy()

candidates["review_status"] = "pending"
candidates["evaluation_status"] = "candidate_only"

candidates.to_csv(OUTPUT, index=False)
excluded.to_csv(EXCLUDED, index=False)

print("\nCHEMISTRY V4 EVALUATION PREPARATION")
print("Mapped input rows:", len(mapped))
print("Unsupported chapter:", (~mapped["supported_chapter"]).sum())
print("Protected exact overlaps:", mapped["protected_overlap"].sum())
print("Pilot exact overlaps:", mapped["pilot_overlap"].sum())
print("Duplicate hashes:", mapped["duplicate_hash"].sum())
print("Eligible candidate rows:", len(candidates))
print("Excluded rows:", len(excluded))

print("\nCHAPTER DISTRIBUTION:")
print(candidates["chapter_candidate"].value_counts().to_string())

print("\nSaved:", OUTPUT)
print("Excluded rows:", EXCLUDED)
print("Original datasets unchanged.")
print("Near-duplicates and label accuracy still require review.")
