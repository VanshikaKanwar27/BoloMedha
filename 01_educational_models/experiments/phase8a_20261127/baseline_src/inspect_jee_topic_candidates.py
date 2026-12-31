from pathlib import Path

import pandas as pd


# ============================================================
# PATHS
# ============================================================

BASE_DIR = Path(__file__).resolve().parent.parent

DATA_PATH = (
    BASE_DIR
    / "data"
    / "jee"
    / "topic"
    / "jee_topic_normalized.csv"
)


# ============================================================
# LOAD DATA
# ============================================================

df = pd.read_csv(DATA_PATH)

print("======================================")
print("JEE TOPIC CLASSIFICATION CANDIDATES")
print("======================================")

print(f"\nTotal normalized rows: {len(df)}")


# ============================================================
# SETTINGS
# ============================================================

MIN_TOPIC_SIZE = 10

subjects = [
    "Mathematics",
    "Physics",
]


# ============================================================
# INSPECT SUBJECTS
# ============================================================

for subject in subjects:

    subject_df = df[
        df["subject"] == subject
    ].copy()

    topic_counts = (
        subject_df["topic"]
        .value_counts()
    )

    eligible_topics = (
        topic_counts[
            topic_counts >= MIN_TOPIC_SIZE
        ]
        .index
        .tolist()
    )

    eligible_df = subject_df[
        subject_df["topic"].isin(
            eligible_topics
        )
    ].copy()

    print("\n")
    print("=" * 70)
    print(subject.upper())
    print("=" * 70)

    print(
        f"Original questions: "
        f"{len(subject_df)}"
    )

    print(
        f"Original topics: "
        f"{subject_df['topic'].nunique()}"
    )

    print(
        f"\nMinimum topic size: "
        f"{MIN_TOPIC_SIZE}"
    )

    print(
        f"Eligible topics: "
        f"{len(eligible_topics)}"
    )

    print(
        f"Questions retained: "
        f"{len(eligible_df)}"
    )

    retained_percentage = (
        len(eligible_df)
        / len(subject_df)
        * 100
    )

    print(
        f"Dataset retained: "
        f"{retained_percentage:.2f}%"
    )

    print("\nEligible topic counts:")

    print(
        eligible_df["topic"]
        .value_counts()
        .to_string()
    )


    # ========================================================
    # ORIGINAL SPLIT DISTRIBUTION
    # ========================================================

    print("\nOriginal split distribution:")

    print(
        eligible_df[
            "original_split"
        ]
        .value_counts()
        .to_string()
    )


    # ========================================================
    # TOPIC x SPLIT TABLE
    # ========================================================

    print("\nTopic x original split:")

    split_table = pd.crosstab(
        eligible_df["topic"],
        eligible_df["original_split"],
    )

    split_table["TOTAL"] = (
        split_table.sum(axis=1)
    )

    split_table = (
        split_table
        .sort_values(
            "TOTAL",
            ascending=False,
        )
    )

    print(
        split_table.to_string()
    )


    # ========================================================
    # DUPLICATE QUESTIONS
    # ========================================================

    normalized_questions = (
        eligible_df["question"]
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

    duplicate_mask = (
        normalized_questions
        .duplicated(
            keep=False
        )
    )

    print(
        "\nRows participating in "
        "exact normalized duplicates:",
        duplicate_mask.sum()
    )


print("\n======================================")
print("INSPECTION COMPLETE")
print("======================================")

print(
    "\nNo dataset files were modified."
)