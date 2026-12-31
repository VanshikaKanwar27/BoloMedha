from pathlib import Path

import pandas as pd


BASE_DIR = Path(__file__).resolve().parent.parent

INPUT_PATH = (
    BASE_DIR
    / "data"
    / "mmlu"
    / "mmlu_5_subjects.csv"
)

OUTPUT_PATH = (
    BASE_DIR
    / "data"
    / "mmlu"
    / "mmlu_5_subjects_clean.csv"
)


print("\nLoading MMLU dataset...")

df = pd.read_csv(INPUT_PATH)

print(f"Original rows: {len(df)}")


# ------------------------------------------------------------
# 1. NORMALIZE QUESTIONS FOR DUPLICATE CHECKING
# ------------------------------------------------------------

df["question_clean"] = (
    df["question"]
    .astype(str)
    .str.strip()
    .str.replace(r"\s+", " ", regex=True)
)


# ------------------------------------------------------------
# 2. ASSIGN SPLIT PRIORITY
# ------------------------------------------------------------

split_priority = {
    "dev": 0,
    "validation": 1,
    "test": 2,
}

df["split_priority"] = df["split"].map(split_priority)


if df["split_priority"].isna().any():
    raise ValueError("Unexpected split found in dataset.")


# ------------------------------------------------------------
# 3. SORT BEFORE REMOVING DUPLICATES
# ------------------------------------------------------------

df = df.sort_values(
    by=["question_clean", "split_priority"]
)


# ------------------------------------------------------------
# 4. REMOVE DUPLICATE QUESTIONS
# ------------------------------------------------------------

before = len(df)

df = df.drop_duplicates(
    subset=["question_clean"],
    keep="first",
)

after = len(df)

removed = before - after


# ------------------------------------------------------------
# 5. REMOVE TEMPORARY CLEANING COLUMNS
# ------------------------------------------------------------

df = df.drop(
    columns=[
        "question_clean",
        "split_priority",
    ]
)


# ------------------------------------------------------------
# 6. VALIDATION CHECKS
# ------------------------------------------------------------

remaining_duplicates = df["question"].duplicated().sum()


print("\n===================================")
print("CLEANING SUMMARY")
print("===================================")

print(f"\nRows before cleaning : {before}")
print(f"Rows after cleaning  : {after}")
print(f"Rows removed         : {removed}")

print(
    f"Remaining exact duplicate questions: "
    f"{remaining_duplicates}"
)

print("\nQuestions per subject:")
print(df["subject"].value_counts())

print("\nQuestions per split:")
print(df["split"].value_counts())

print("\nMissing values:")
print(df.isnull().sum())


# ------------------------------------------------------------
# 7. SAVE CLEAN DATASET
# ------------------------------------------------------------

df.to_csv(
    OUTPUT_PATH,
    index=False,
)

print("\nClean dataset saved to:")
print(OUTPUT_PATH)