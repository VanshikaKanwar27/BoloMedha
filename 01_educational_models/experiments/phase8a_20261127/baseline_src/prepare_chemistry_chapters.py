
import pandas as pd
import re
from pathlib import Path

BASE = Path(__file__).resolve().parent.parent
SOURCE = BASE / "data" / "jee" / "jee_master.csv"
OUTPUT_DIR = BASE / "data" / "expanded" / "chemistry"
OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

df = pd.read_csv(SOURCE)
df = df[df["subject"] == "Chemistry"].copy()

def normalize(value):
    if pd.isna(value):
        return ""
    return re.sub(r"\s+", " ", str(value).strip().lower())

CHAPTER_MAP = {
    "atomic structure": "Structure of Atom",
    "structure of atom": "Structure of Atom",
    "chemical bonding": "Chemical Bonding and Molecular Structure",
    "chemical equilibrium": "Equilibrium",
    "ionic equilibrium": "Equilibrium",
    "chemical and ionic equilibrium": "Equilibrium",
    "chemical & ionic eqilibrium": "Equilibrium",
    "thermodynamics": "Thermodynamics",
    "electrochemistry": "Electrochemistry",
    "chemical kinetics": "Chemical Kinetics",
    "coordination compounds": "Coordination Compounds",
    "mole concept": "Some Basic Concepts of Chemistry",
    "some basic concepts of chemistry": "Some Basic Concepts of Chemistry",
    "redox reaction": "Redox Reactions",
    "hydrocarbon": "Hydrocarbons",
    "hydrocarbons": "Hydrocarbons",
    "alcohols, phenols and ethers": "Alcohols, Phenols and Ethers",
    "alcohol, phenol and ethers": "Alcohols, Phenols and Ethers",
    "haloalkanes & haloarenes": "Haloalkanes and Haloarenes",
    "biomolecules": "Biomolecules",
    "periodic properties": "Classification of Elements and Periodicity in Properties",
    "periodic table": "Classification of Elements and Periodicity in Properties",
    "aldehydes, ketones & carboxylic acids":
        "Aldehydes, Ketones and Carboxylic Acids",
}

def map_chapter(row):
    subtopic = normalize(row["subtopic_raw"])
    topic = normalize(row["topic_raw"])

    if subtopic in CHAPTER_MAP:
        return CHAPTER_MAP[subtopic]

    if topic in CHAPTER_MAP:
        return CHAPTER_MAP[topic]

    return "REVIEW_REQUIRED"

df["chapter_candidate"] = df.apply(map_chapter, axis=1)

df["question"] = df["question"].fillna("").astype(str).str.strip()
df["review_status"] = "pending"

# Keep only rows containing question text.
df = df[df["question"] != ""].copy()

# Flag duplicate question text without silently deleting records.
df["normalized_question"] = (
    df["question"]
    .str.lower()
    .str.replace(r"\s+", " ", regex=True)
    .str.strip()
)

df["duplicate_question"] = df.duplicated(
    "normalized_question", keep=False
)

mapped = df[
    (df["chapter_candidate"] != "REVIEW_REQUIRED")
    & (~df["duplicate_question"])
].copy()

review = df[
    (df["chapter_candidate"] == "REVIEW_REQUIRED")
    | (df["duplicate_question"])
].copy()

mapped.to_csv(
    OUTPUT_DIR / "chemistry_mapped_candidates.csv",
    index=False
)

review.to_csv(
    OUTPUT_DIR / "chemistry_review_required.csv",
    index=False
)

print("\nCHEMISTRY DATA PREPARATION")
print("Original Chemistry rows: 738")
print("Nonempty questions:", len(df))
print("Mapped candidate questions:", len(mapped))
print("Review required:", len(review))
print("Duplicate rows flagged:", df["duplicate_question"].sum())
print("\nCHAPTER DISTRIBUTION:")
print(mapped["chapter_candidate"].value_counts().to_string())
print("\nFiles saved to:", OUTPUT_DIR)
print("Original dataset unchanged.")
print("Chapter labels require verification.")
