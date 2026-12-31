from pathlib import Path

import pandas as pd
from sklearn.model_selection import train_test_split


BASE_DIR = Path(__file__).resolve().parent.parent

INPUT_PATH = (
    BASE_DIR
    / "data"
    / "mmlu"
    / "mmlu_5_subjects_clean.csv"
)

OUTPUT_DIR = (
    BASE_DIR
    / "data"
    / "mmlu"
    / "classifier_splits"
)

OUTPUT_DIR.mkdir(parents=True, exist_ok=True)


# ============================================================
# 1. LOAD CLEAN DATASET
# ============================================================

print("\nLoading clean MMLU dataset...")

df = pd.read_csv(INPUT_PATH)

print(f"Total clean questions: {len(df)}")


# ============================================================
# 2. PRESERVE ORIGINAL MMLU SPLIT
# ============================================================

df = df.rename(
    columns={
        "split": "original_split"
    }
)


# ============================================================
# 3. CREATE TRAIN + TEMP SPLIT
# ============================================================

train_df, temp_df = train_test_split(
    df,
    test_size=0.30,
    random_state=42,
    stratify=df["subject"],
)


# ============================================================
# 4. DIVIDE TEMP INTO VALIDATION + TEST
# ============================================================

validation_df, test_df = train_test_split(
    temp_df,
    test_size=0.50,
    random_state=42,
    stratify=temp_df["subject"],
)


# ============================================================
# 5. ADD NEW CLASSIFIER SPLIT LABEL
# ============================================================

train_df = train_df.copy()
validation_df = validation_df.copy()
test_df = test_df.copy()

train_df["classifier_split"] = "train"
validation_df["classifier_split"] = "validation"
test_df["classifier_split"] = "test"


# ============================================================
# 6. VERIFY NO QUESTION OVERLAP
# ============================================================

train_questions = set(train_df["question"])
validation_questions = set(validation_df["question"])
test_questions = set(test_df["question"])

train_validation_overlap = (
    train_questions & validation_questions
)

train_test_overlap = (
    train_questions & test_questions
)

validation_test_overlap = (
    validation_questions & test_questions
)


# ============================================================
# 7. PRINT SUMMARY
# ============================================================

print("\n===================================")
print("CLASSIFIER DATASET SPLIT SUMMARY")
print("===================================")

print(f"\nTrain questions      : {len(train_df)}")
print(f"Validation questions : {len(validation_df)}")
print(f"Test questions       : {len(test_df)}")

print(
    "\nTrain/Validation overlap:",
    len(train_validation_overlap),
)

print(
    "Train/Test overlap:",
    len(train_test_overlap),
)

print(
    "Validation/Test overlap:",
    len(validation_test_overlap),
)


print("\nTRAIN distribution:")
print(train_df["subject"].value_counts())

print("\nVALIDATION distribution:")
print(validation_df["subject"].value_counts())

print("\nTEST distribution:")
print(test_df["subject"].value_counts())


# ============================================================
# 8. SAVE SPLITS
# ============================================================

train_df.to_csv(
    OUTPUT_DIR / "train.csv",
    index=False,
)

validation_df.to_csv(
    OUTPUT_DIR / "validation.csv",
    index=False,
)

test_df.to_csv(
    OUTPUT_DIR / "test.csv",
    index=False,
)


print("\nClassifier datasets saved to:")
print(OUTPUT_DIR)