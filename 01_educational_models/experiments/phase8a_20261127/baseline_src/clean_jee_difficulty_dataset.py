from pathlib import Path
import re

import pandas as pd


# ============================================================
# PATHS
# ============================================================

BASE_DIR = Path(__file__).resolve().parent.parent

INPUT_PATH = (
    BASE_DIR
    / "data"
    / "jee"
    / "jee_difficulty_clean.csv"
)

OUTPUT_DIR = (
    BASE_DIR
    / "data"
    / "jee"
    / "difficulty_splits"
)

OUTPUT_DIR.mkdir(
    parents=True,
    exist_ok=True
)


# ============================================================
# LOAD DATA
# ============================================================

df = pd.read_csv(INPUT_PATH)

print("======================================")
print("JEE DIFFICULTY FINAL CLEANING")
print("======================================")

print(f"\nStarting rows: {len(df)}")


# ============================================================
# REMOVE MISSING QUESTIONS
# ============================================================

missing_question_mask = (
    df["question"].isna()
    | (df["question"].astype(str).str.strip() == "")
)

missing_count = missing_question_mask.sum()

df = df[
    ~missing_question_mask
].copy()

print(
    f"Removed missing/empty questions: "
    f"{missing_count}"
)


# ============================================================
# REMOVE IMAGE-ONLY / NON-INFORMATIVE QUESTIONS
# ============================================================

def is_image_only(question):

    text = str(question).strip()

    # Remove [IMAGE] markers
    cleaned = re.sub(
        r"\[IMAGE\]",
        "",
        text,
        flags=re.IGNORECASE,
    )

    cleaned = cleaned.strip()

    # Completely image-only
    if not cleaned:
        return True

    # Extremely short fragments that depend on image,
    # e.g. "If [IMAGE] then"
    if "[IMAGE]" in text.upper():

        words = re.findall(
            r"[A-Za-z0-9]+",
            cleaned
        )

        if len(words) <= 3:
            return True

    return False


image_only_mask = df["question"].apply(
    is_image_only
)

image_only_count = image_only_mask.sum()

df = df[
    ~image_only_mask
].copy()

print(
    f"Removed image-only/non-informative "
    f"questions: {image_only_count}"
)


# ============================================================
# NORMALIZE QUESTION TEXT
# ============================================================

df["question_normalized"] = (
    df["question"]
    .astype(str)
    .str.lower()
    .str.replace(
        r"\s+",
        " ",
        regex=True
    )
    .str.strip()
)


# ============================================================
# FIND CONFLICTING DUPLICATE GROUPS
# ============================================================

conflicting_questions = set()

for question, group in df.groupby(
    "question_normalized"
):

    difficulties = (
        group["difficulty"]
        .dropna()
        .unique()
    )

    if len(difficulties) > 1:
        conflicting_questions.add(
            question
        )


conflicting_rows = df[
    df["question_normalized"].isin(
        conflicting_questions
    )
]

print(
    "\nConflicting duplicate groups removed:",
    len(conflicting_questions)
)

print(
    "Rows removed because of "
    "conflicting duplicate labels:",
    len(conflicting_rows)
)


df = df[
    ~df["question_normalized"].isin(
        conflicting_questions
    )
].copy()


# ============================================================
# DEDUPLICATE SAME-LABEL QUESTIONS
# ============================================================

clean_rows = []

for question, group in df.groupby(
    "question_normalized",
    sort=False,
):

    # Not duplicated
    if len(group) == 1:

        clean_rows.append(
            group.iloc[0]
        )

        continue

    # If duplicate appears in TEST,
    # preserve one TEST copy.
    test_rows = group[
        group["original_split"]
        == "test"
    ]

    if len(test_rows) > 0:

        clean_rows.append(
            test_rows.iloc[0]
        )

    else:

        # Train-only duplicate:
        # preserve one copy.
        clean_rows.append(
            group.iloc[0]
        )


clean_df = pd.DataFrame(
    clean_rows
).reset_index(drop=True)


# ============================================================
# VERIFY NO EXACT DUPLICATES
# ============================================================

remaining_duplicates = (
    clean_df["question_normalized"]
    .duplicated()
    .sum()
)

print(
    "\nRemaining exact normalized duplicates:",
    remaining_duplicates
)


# ============================================================
# SPLIT BACK INTO TRAIN AND TEST
# ============================================================

train_df = clean_df[
    clean_df["original_split"]
    == "train"
].copy()

test_df = clean_df[
    clean_df["original_split"]
    == "test"
].copy()


# ============================================================
# VERIFY ZERO TRAIN/TEST OVERLAP
# ============================================================

train_questions = set(
    train_df["question_normalized"]
)

test_questions = set(
    test_df["question_normalized"]
)

overlap = (
    train_questions
    & test_questions
)

print(
    "Train/test exact question overlap:",
    len(overlap)
)


# ============================================================
# REPORT DISTRIBUTIONS
# ============================================================

print("\n======================================")
print("FINAL CLEAN DATASET")
print("======================================")

print(
    f"\nTotal clean rows: "
    f"{len(clean_df)}"
)

print(
    f"Train rows: "
    f"{len(train_df)}"
)

print(
    f"Test rows: "
    f"{len(test_df)}"
)

print("\nOverall difficulty distribution:")

print(
    clean_df["difficulty"]
    .value_counts()
)

print("\nTrain difficulty distribution:")

print(
    train_df["difficulty"]
    .value_counts()
)

print("\nTest difficulty distribution:")

print(
    test_df["difficulty"]
    .value_counts()
)

print("\nSubject distribution:")

print(
    clean_df["subject"]
    .value_counts()
)


# ============================================================
# SAVE
# ============================================================

MASTER_OUTPUT = (
    OUTPUT_DIR
    / "jee_difficulty_final_clean.csv"
)

TRAIN_OUTPUT = (
    OUTPUT_DIR
    / "train.csv"
)

TEST_OUTPUT = (
    OUTPUT_DIR
    / "test.csv"
)


clean_df.to_csv(
    MASTER_OUTPUT,
    index=False
)

train_df.to_csv(
    TRAIN_OUTPUT,
    index=False
)

test_df.to_csv(
    TEST_OUTPUT,
    index=False
)


print("\nSaved:")
print(MASTER_OUTPUT)
print(TRAIN_OUTPUT)
print(TEST_OUTPUT)