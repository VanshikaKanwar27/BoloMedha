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
    / "topic"
    / "clean"
)

TRAIN_ORIGINAL_PATH = (
    DATA_DIR
    / "train_original.csv"
)

TEST_PATH = (
    DATA_DIR
    / "test.csv"
)

OUTPUT_DIR = (
    DATA_DIR
    / "splits"
)

OUTPUT_DIR.mkdir(
    parents=True,
    exist_ok=True,
)


# ============================================================
# SETTINGS
# ============================================================

RANDOM_STATE = 42
VALIDATION_SIZE = 0.20

SUBJECTS = [
    "Mathematics",
    "Physics",
]


# ============================================================
# LOAD DATA
# ============================================================

train_original = pd.read_csv(
    TRAIN_ORIGINAL_PATH
)

test_df = pd.read_csv(
    TEST_PATH
)


print("======================================")
print("JEE TOPIC TRAIN / VALIDATION SPLITS")
print("======================================")

print(
    f"\nOriginal training examples: "
    f"{len(train_original)}"
)

print(
    f"Locked test examples: "
    f"{len(test_df)}"
)


# ============================================================
# SPLIT EACH SUBJECT SEPARATELY
# ============================================================

for subject in SUBJECTS:

    print("\n")
    print("=" * 70)
    print(subject.upper())
    print("=" * 70)

    subject_train = train_original[
        train_original["subject"] == subject
    ].copy()

    subject_test = test_df[
        test_df["subject"] == subject
    ].copy()


    print(
        f"Original train pool: "
        f"{len(subject_train)}"
    )

    print(
        f"Locked test: "
        f"{len(subject_test)}"
    )

    print(
        f"Number of topics: "
        f"{subject_train['topic'].nunique()}"
    )


    # ========================================================
    # STRATIFIED TRAIN / VALIDATION
    # ========================================================

    train_final, validation = train_test_split(
        subject_train,
        test_size=VALIDATION_SIZE,
        random_state=RANDOM_STATE,
        stratify=subject_train["topic"],
    )


    # ========================================================
    # REPORT
    # ========================================================

    print(
        f"\nFinal training examples: "
        f"{len(train_final)}"
    )

    print(
        f"Validation examples: "
        f"{len(validation)}"
    )

    print(
        f"Test examples: "
        f"{len(subject_test)}"
    )


    print("\nTRAIN topic distribution:")

    print(
        train_final["topic"]
        .value_counts()
        .sort_index()
        .to_string()
    )


    print("\nVALIDATION topic distribution:")

    print(
        validation["topic"]
        .value_counts()
        .sort_index()
        .to_string()
    )


    print("\nTEST topic distribution:")

    print(
        subject_test["topic"]
        .value_counts()
        .sort_index()
        .to_string()
    )


    # ========================================================
    # CHECK TOPIC COVERAGE
    # ========================================================

    train_topics = set(
        train_final["topic"]
    )

    validation_topics = set(
        validation["topic"]
    )

    test_topics = set(
        subject_test["topic"]
    )


    print("\nTopic coverage checks:")

    print(
        "Validation topics missing from train:",
        len(
            validation_topics
            - train_topics
        ),
    )

    print(
        "Test topics missing from train:",
        len(
            test_topics
            - train_topics
        ),
    )


    # ========================================================
    # EXACT QUESTION OVERLAP CHECK
    # ========================================================

    def normalize_questions(series):

        return set(
            series
            .fillna("")
            .astype(str)
            .str.strip()
            .str.lower()
            .str.replace(
                r"\s+",
                " ",
                regex=True,
            )
        )


    train_questions = normalize_questions(
        train_final["question"]
    )

    validation_questions = normalize_questions(
        validation["question"]
    )

    test_questions = normalize_questions(
        subject_test["question"]
    )


    print("\nExact question overlap checks:")

    print(
        "Train / Validation:",
        len(
            train_questions
            & validation_questions
        ),
    )

    print(
        "Train / Test:",
        len(
            train_questions
            & test_questions
        ),
    )

    print(
        "Validation / Test:",
        len(
            validation_questions
            & test_questions
        ),
    )


    # ========================================================
    # SAVE
    # ========================================================

    subject_slug = (
        subject
        .lower()
        .replace(" ", "_")
    )

    subject_output_dir = (
        OUTPUT_DIR
        / subject_slug
    )

    subject_output_dir.mkdir(
        parents=True,
        exist_ok=True,
    )


    train_final.to_csv(
        subject_output_dir
        / "train.csv",
        index=False,
    )

    validation.to_csv(
        subject_output_dir
        / "validation.csv",
        index=False,
    )

    subject_test.to_csv(
        subject_output_dir
        / "test.csv",
        index=False,
    )


    print(
        "\nSaved to:"
    )

    print(
        subject_output_dir
    )


print("\n======================================")
print("SPLIT CREATION COMPLETE")
print("======================================")

print(
    "\nThe original held-out test examples "
    "were not used to create validation sets."
)