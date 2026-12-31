from pathlib import Path

import pandas as pd
from datasets import load_dataset


# ============================================================
# PATHS
# ============================================================

BASE_DIR = Path(__file__).resolve().parent.parent

OUTPUT_DIR = (
    BASE_DIR
    / "data"
    / "jee"
)

OUTPUT_DIR.mkdir(
    parents=True,
    exist_ok=True
)


# ============================================================
# DATASET CONFIGURATIONS
# ============================================================

CONFIGS = [
    "physics",
    "chemistry",
    "mathematics",
]


# ============================================================
# DIFFICULTY NORMALIZATION
# ============================================================

DIFFICULTY_MAP = {
    "easy": "Easy",

    "moderate": "Moderate",
    "medium": "Moderate",
    "modertae": "Moderate",

    "tough": "Tough",
    "hard": "Tough",
    "difficult": "Tough",
}


def clean_difficulty(value):

    if value is None:
        return None

    value = str(value).strip()

    if not value:
        return None

    normalized = value.lower()

    return DIFFICULTY_MAP.get(
        normalized,
        None
    )


# ============================================================
# SIMPLE TEXT CLEANING
# ============================================================

def clean_text(value):

    if value is None:
        return None

    value = " ".join(
        str(value).split()
    )

    if not value:
        return None

    return value


# ============================================================
# LOAD DATA
# ============================================================

rows = []

for config in CONFIGS:

    print(
        f"\nLoading {config}..."
    )

    dataset = load_dataset(
        "eQOURSE/jee-main-questions",
        config
    )

    for split_name in [
        "train",
        "test",
    ]:

        split = dataset[split_name]

        print(
            f"  {split_name}: "
            f"{len(split)} rows"
        )

        for row in split:

            rows.append({
                "question_id":
                    row["question_id"],

                "question":
                    clean_text(
                        row["question"]
                    ),

                "subject":
                    clean_text(
                        row["subject"]
                    ),

                "topic_raw":
                    clean_text(
                        row["topic"]
                    ),

                "subtopic_raw":
                    clean_text(
                        row["subtopic"]
                    ),

                "difficulty_raw":
                    clean_text(
                        row["difficulty"]
                    ),

                "difficulty":
                    clean_difficulty(
                        row["difficulty"]
                    ),

                "question_type":
                    clean_text(
                        row["question_type"]
                    ),

                "exam":
                    clean_text(
                        row["exam"]
                    ),

                "source_paper":
                    clean_text(
                        row["source_paper"]
                    ),

                "original_split":
                    split_name,
            })


# ============================================================
# CREATE DATAFRAME
# ============================================================

df = pd.DataFrame(rows)

print("\n======================================")
print("RAW COMBINED DATASET")
print("======================================")

print(f"Total rows: {len(df)}")

print("\nSubject distribution:")
print(
    df["subject"].value_counts(
        dropna=False
    )
)


# ============================================================
# DUPLICATE CHECK
# ============================================================

duplicate_questions = (
    df["question"]
    .duplicated(
        keep=False
    )
    .sum()
)

print(
    "\nRows participating in "
    f"duplicate questions: "
    f"{duplicate_questions}"
)


# ============================================================
# DIFFICULTY REPORT
# ============================================================

print("\nRaw difficulty labels:")

print(
    df["difficulty_raw"]
    .value_counts(
        dropna=False
    )
)

print("\nClean difficulty labels:")

print(
    df["difficulty"]
    .value_counts(
        dropna=False
    )
)

valid_difficulty = (
    df["difficulty"].notna().sum()
)

invalid_difficulty = (
    df["difficulty"].isna().sum()
)

print(
    f"\nValid difficulty rows: "
    f"{valid_difficulty}"
)

print(
    f"Excluded/unknown difficulty rows: "
    f"{invalid_difficulty}"
)


# ============================================================
# SAVE MASTER DATASET
# ============================================================

MASTER_PATH = (
    OUTPUT_DIR
    / "jee_master.csv"
)

df.to_csv(
    MASTER_PATH,
    index=False
)

print(
    "\nMaster dataset saved to:"
)

print(MASTER_PATH)


# ============================================================
# SAVE DIFFICULTY DATASET
# ============================================================

difficulty_df = df[
    df["difficulty"].notna()
].copy()

DIFFICULTY_PATH = (
    OUTPUT_DIR
    / "jee_difficulty_clean.csv"
)

difficulty_df.to_csv(
    DIFFICULTY_PATH,
    index=False
)

print(
    "\nDifficulty dataset saved to:"
)

print(DIFFICULTY_PATH)