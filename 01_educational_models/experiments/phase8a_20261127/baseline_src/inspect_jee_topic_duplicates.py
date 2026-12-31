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

df = df[
    df["subject"].isin(
        ["Mathematics", "Physics"]
    )
].copy()


# ============================================================
# NORMALIZE QUESTION TEXT FOR DUPLICATE DETECTION
# ============================================================

df["question_normalized"] = (
    df["question"]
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


print("======================================")
print("JEE TOPIC DUPLICATE INSPECTION")
print("======================================")


# ============================================================
# INSPECT EACH SUBJECT
# ============================================================

for subject in [
    "Mathematics",
    "Physics",
]:

    subject_df = df[
        df["subject"] == subject
    ].copy()

    print("\n")
    print("=" * 70)
    print(subject.upper())
    print("=" * 70)

    # --------------------------------------------------------
    # FIND DUPLICATE GROUPS
    # --------------------------------------------------------

    duplicate_df = subject_df[
        subject_df[
            "question_normalized"
        ].duplicated(
            keep=False
        )
    ].copy()

    duplicate_groups = (
        duplicate_df
        .groupby(
            "question_normalized",
            dropna=False,
        )
    )

    print(
        "Rows participating in duplicate groups:",
        len(duplicate_df),
    )

    print(
        "Unique duplicate question groups:",
        duplicate_df[
            "question_normalized"
        ].nunique(),
    )


    # --------------------------------------------------------
    # COUNT CONFLICTING TOPIC LABELS
    # --------------------------------------------------------

    conflicting_groups = 0
    conflicting_rows = 0

    cross_split_groups = 0

    same_label_groups = 0

    for _, group in duplicate_groups:

        unique_topics = (
            group["topic"]
            .dropna()
            .unique()
        )

        unique_splits = (
            group["original_split"]
            .dropna()
            .unique()
        )

        if len(unique_topics) > 1:

            conflicting_groups += 1
            conflicting_rows += len(group)

        else:

            same_label_groups += 1

        if len(unique_splits) > 1:

            cross_split_groups += 1


    print(
        "Same-label duplicate groups:",
        same_label_groups,
    )

    print(
        "Conflicting-topic duplicate groups:",
        conflicting_groups,
    )

    print(
        "Rows in conflicting-topic groups:",
        conflicting_rows,
    )

    print(
        "Duplicate groups crossing train/test:",
        cross_split_groups,
    )


    # --------------------------------------------------------
    # SHOW CONFLICTING EXAMPLES
    # --------------------------------------------------------

    print("\n--------------------------------------")
    print("CONFLICTING TOPIC EXAMPLES")
    print("--------------------------------------")

    shown = 0

    for question, group in duplicate_groups:

        if group["topic"].nunique() <= 1:
            continue

        print("\nQUESTION:")
        print(question[:500])

        print("\nROWS:")

        print(
            group[
                [
                    "question_id",
                    "topic_raw",
                    "topic",
                    "original_split",
                ]
            ].to_string(
                index=False
            )
        )

        shown += 1

        if shown >= 10:
            break


    # --------------------------------------------------------
    # SHOW CROSS-SPLIT EXAMPLES
    # --------------------------------------------------------

    print("\n--------------------------------------")
    print("CROSS TRAIN/TEST DUPLICATE EXAMPLES")
    print("--------------------------------------")

    shown = 0

    for question, group in duplicate_groups:

        if (
            group["original_split"]
            .nunique()
            <= 1
        ):
            continue

        print("\nQUESTION:")
        print(question[:500])

        print("\nROWS:")

        print(
            group[
                [
                    "question_id",
                    "topic_raw",
                    "topic",
                    "original_split",
                ]
            ].to_string(
                index=False
            )
        )

        shown += 1

        if shown >= 10:
            break


print("\n======================================")
print("INSPECTION COMPLETE")
print("======================================")

print("\nNo dataset files were modified.")