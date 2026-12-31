from pathlib import Path

import pandas as pd
from sklearn.model_selection import train_test_split


# ============================================================
# PATHS
# ============================================================

BASE_DIR = Path(__file__).resolve().parent.parent

DATA_DIR = (
    BASE_DIR
    / "data"
    / "jee"
    / "difficulty_splits"
)

INPUT_PATH = DATA_DIR / "train.csv"

TRAIN_OUTPUT = DATA_DIR / "train_final.csv"
VALIDATION_OUTPUT = DATA_DIR / "validation.csv"


# ============================================================
# LOAD ORIGINAL TRAINING DATA
# ============================================================

df = pd.read_csv(INPUT_PATH)

print("======================================")
print("JEE DIFFICULTY TRAIN/VALIDATION SPLIT")
print("======================================")

print(f"\nOriginal training rows: {len(df)}")


# ============================================================
# STRATIFIED TRAIN / VALIDATION SPLIT
# ============================================================

train_df, validation_df = train_test_split(
    df,
    test_size=0.15,
    random_state=42,
    stratify=df["difficulty"],
)


# ============================================================
# REPORT
# ============================================================

print(f"\nFinal training rows: {len(train_df)}")
print(f"Validation rows: {len(validation_df)}")

print("\nTraining difficulty distribution:")
print(
    train_df["difficulty"].value_counts()
)

print("\nValidation difficulty distribution:")
print(
    validation_df["difficulty"].value_counts()
)

print("\nTraining subject distribution:")
print(
    train_df["subject"].value_counts()
)

print("\nValidation subject distribution:")
print(
    validation_df["subject"].value_counts()
)


# ============================================================
# VERIFY NO OVERLAP
# ============================================================

train_questions = set(
    train_df["question_normalized"]
)

validation_questions = set(
    validation_df["question_normalized"]
)

overlap = train_questions & validation_questions

print(
    "\nTrain/validation exact question overlap:",
    len(overlap)
)


# ============================================================
# SAVE
# ============================================================

train_df.to_csv(
    TRAIN_OUTPUT,
    index=False
)

validation_df.to_csv(
    VALIDATION_OUTPUT,
    index=False
)

print("\nSaved:")
print(TRAIN_OUTPUT)
print(VALIDATION_OUTPUT)