from pathlib import Path

import pandas as pd


BASE_DIR = Path(__file__).resolve().parent.parent

DATA_PATH = (
    BASE_DIR
    / "data"
    / "jee"
    / "jee_master.csv"
)


# ============================================================
# LOAD DATA
# ============================================================

df = pd.read_csv(DATA_PATH)

print("======================================")
print("TOPIC → SUBTOPIC RELATIONSHIP")
print("======================================")

print(f"\nTotal rows: {len(df)}")


# ============================================================
# INSPECT EACH SUBJECT
# ============================================================

for subject in sorted(
    df["subject"].dropna().unique()
):

    subject_df = df[
        df["subject"] == subject
    ]

    print("\n")
    print("=" * 70)
    print(subject.upper())
    print("=" * 70)

    topic_counts = (
        subject_df["topic_raw"]
        .dropna()
        .value_counts()
    )

    # Inspect the 15 most common topics
    for topic in topic_counts.head(15).index:

        topic_df = subject_df[
            subject_df["topic_raw"] == topic
        ]

        print("\n--------------------------------------")
        print(
            f"TOPIC: {topic} "
            f"({len(topic_df)} questions)"
        )
        print("--------------------------------------")

        subtopic_counts = (
            topic_df["subtopic_raw"]
            .fillna("[MISSING]")
            .value_counts()
        )

        print(
            f"Unique subtopics: "
            f"{topic_df['subtopic_raw'].nunique(dropna=True)}"
        )

        print("\nMost common subtopics:")

        print(
            subtopic_counts
            .head(15)
            .to_string()
        )


# ============================================================
# MISSING TOPIC ANALYSIS
# ============================================================

print("\n")
print("======================================")
print("MISSING TOPIC BUT AVAILABLE SUBTOPIC")
print("======================================")

for subject in sorted(
    df["subject"].dropna().unique()
):

    subject_df = df[
        df["subject"] == subject
    ]

    missing_topic = subject_df[
        subject_df["topic_raw"].isna()
    ]

    has_subtopic = missing_topic[
        missing_topic["subtopic_raw"].notna()
    ]

    print(f"\n{subject}")

    print(
        f"Missing topic: "
        f"{len(missing_topic)}"
    )

    print(
        f"Missing topic but has subtopic: "
        f"{len(has_subtopic)}"
    )

    if len(has_subtopic) > 0:

        print("\nMost common available subtopics:")

        print(
            has_subtopic["subtopic_raw"]
            .value_counts()
            .head(20)
            .to_string()
        )


print("\n======================================")
print("INSPECTION COMPLETE")
print("======================================")

print("\nNo dataset files were modified.")