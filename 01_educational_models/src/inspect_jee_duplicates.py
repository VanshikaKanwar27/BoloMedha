from pathlib import Path

import pandas as pd


BASE_DIR = Path(__file__).resolve().parent.parent

DATA_PATH = (
    BASE_DIR
    / "data"
    / "jee"
    / "jee_difficulty_clean.csv"
)


# ============================================================
# LOAD DATA
# ============================================================

df = pd.read_csv(DATA_PATH)

print("======================================")
print("JEE DUPLICATE ANALYSIS")
print("======================================")

print(f"\nTotal valid rows: {len(df)}")


# ============================================================
# NORMALIZE QUESTION TEXT FOR COMPARISON
# ============================================================

df["question_normalized"] = (
    df["question"]
    .fillna("")
    .astype(str)
    .str.lower()
    .str.replace(r"\s+", " ", regex=True)
    .str.strip()
)


# ============================================================
# FIND DUPLICATE GROUPS
# ============================================================

duplicate_mask = df.duplicated(
    subset=["question_normalized"],
    keep=False
)

duplicates = df[
    duplicate_mask
].copy()

print(
    "Rows participating in duplicate groups:",
    len(duplicates)
)

print(
    "Unique duplicated question texts:",
    duplicates["question_normalized"].nunique()
)


# ============================================================
# CROSS-SPLIT DUPLICATES
# ============================================================

cross_split_questions = []

train_only_questions = []
test_only_questions = []

for question, group in duplicates.groupby(
    "question_normalized"
):

    splits = set(
        group["original_split"]
    )

    if splits == {"train", "test"}:
        cross_split_questions.append(question)

    elif splits == {"train"}:
        train_only_questions.append(question)

    elif splits == {"test"}:
        test_only_questions.append(question)


print(
    "\nDuplicate groups inside TRAIN only:",
    len(train_only_questions)
)

print(
    "Duplicate groups inside TEST only:",
    len(test_only_questions)
)

print(
    "Duplicate groups crossing TRAIN and TEST:",
    len(cross_split_questions)
)


# ============================================================
# LABEL CONFLICT CHECK
# ============================================================

conflicting_difficulty = []

for question, group in duplicates.groupby(
    "question_normalized"
):

    difficulties = (
        group["difficulty"]
        .dropna()
        .unique()
    )

    if len(difficulties) > 1:
        conflicting_difficulty.append(
            (
                question,
                list(difficulties),
            )
        )


print(
    "\nDuplicate groups with conflicting "
    "difficulty labels:",
    len(conflicting_difficulty)
)


# ============================================================
# SHOW CROSS-SPLIT EXAMPLES
# ============================================================

print("\n======================================")
print("CROSS-SPLIT EXAMPLES")
print("======================================")

for number, question in enumerate(
    cross_split_questions[:10],
    start=1,
):

    group = df[
        df["question_normalized"]
        == question
    ]

    print(f"\nExample {number}")

    print(
        group[
            [
                "question_id",
                "subject",
                "difficulty",
                "original_split",
                "question",
            ]
        ].to_string(
            index=False
        )
    )


# ============================================================
# SHOW LABEL CONFLICT EXAMPLES
# ============================================================

print("\n======================================")
print("CONFLICTING DIFFICULTY EXAMPLES")
print("======================================")

for number, (
    question,
    difficulties,
) in enumerate(
    conflicting_difficulty[:10],
    start=1,
):

    print(
        f"\nExample {number}: "
        f"{difficulties}"
    )

    group = df[
        df["question_normalized"]
        == question
    ]

    print(
        group[
            [
                "question_id",
                "subject",
                "difficulty",
                "original_split",
                "question",
            ]
        ].to_string(
            index=False
        )
    )