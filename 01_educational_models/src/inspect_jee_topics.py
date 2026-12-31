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
    / "jee_master.csv"
)


# ============================================================
# LOAD DATA
# ============================================================

print("Loading JEE master dataset...")

df = pd.read_csv(DATA_PATH)

print(f"Total rows: {len(df)}")

print("\nAvailable columns:")
print(df.columns.tolist())


# ============================================================
# BASIC TOPIC INFORMATION
# ============================================================

print("\n======================================")
print("JEE TOPIC INSPECTION")
print("======================================")

print(
    "\nMissing topic labels:",
    df["topic_raw"].isna().sum()
)

print(
    "Unique raw topic labels:",
    df["topic_raw"].nunique(dropna=True)
)

print(
    "Missing subtopic labels:",
    df["subtopic_raw"].isna().sum()
)

print(
    "Unique raw subtopic labels:",
    df["subtopic_raw"].nunique(dropna=True)
)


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
    print("=" * 60)
    print(subject.upper())
    print("=" * 60)

    print(
        f"Total questions: "
        f"{len(subject_df)}"
    )

    print(
        f"Missing topics: "
        f"{subject_df['topic_raw'].isna().sum()}"
    )

    print(
        f"Unique topics: "
        f"{subject_df['topic_raw'].nunique(dropna=True)}"
    )

    print(
        f"Missing subtopics: "
        f"{subject_df['subtopic_raw'].isna().sum()}"
    )

    print(
        f"Unique subtopics: "
        f"{subject_df['subtopic_raw'].nunique(dropna=True)}"
    )

    print("\nTopic counts:")

    topic_counts = (
        subject_df["topic_raw"]
        .fillna("[MISSING]")
        .value_counts()
    )

    print(topic_counts.to_string())


# ============================================================
# BASIC NORMALIZATION CHECK
# ============================================================

print("\n")
print("======================================")
print("TOPIC NORMALIZATION CHECK")
print("======================================")

raw_topics = (
    df["topic_raw"]
    .dropna()
    .astype(str)
)

normalized_topics = (
    raw_topics
    .str.strip()
    .str.lower()
    .str.replace(
        r"\s+",
        " ",
        regex=True,
    )
)

print(
    "\nUnique raw topics:",
    raw_topics.nunique()
)

print(
    "Unique after basic normalization:",
    normalized_topics.nunique()
)

print(
    "Potential case/whitespace variants:",
    raw_topics.nunique()
    - normalized_topics.nunique()
)


# ============================================================
# NORMALIZATION CHECK PER SUBJECT
# ============================================================

print("\n")
print("======================================")
print("NORMALIZATION CHECK BY SUBJECT")
print("======================================")

for subject in sorted(
    df["subject"].dropna().unique()
):

    subject_topics = (
        df.loc[
            df["subject"] == subject,
            "topic_raw",
        ]
        .dropna()
        .astype(str)
    )

    normalized_subject_topics = (
        subject_topics
        .str.strip()
        .str.lower()
        .str.replace(
            r"\s+",
            " ",
            regex=True,
        )
    )

    print(f"\n{subject}")

    print(
        "Raw unique topics:",
        subject_topics.nunique()
    )

    print(
        "After basic normalization:",
        normalized_subject_topics.nunique()
    )

    print(
        "Potential variants:",
        subject_topics.nunique()
        - normalized_subject_topics.nunique()
    )


# ============================================================
# LOW-FREQUENCY TOPICS
# ============================================================

print("\n")
print("======================================")
print("LOW-FREQUENCY TOPICS")
print("======================================")

for subject in sorted(
    df["subject"].dropna().unique()
):

    subject_df = df[
        df["subject"] == subject
    ]

    counts = (
        subject_df["topic_raw"]
        .dropna()
        .value_counts()
    )

    low_frequency = counts[
        counts < 5
    ]

    print(f"\n{subject}")

    print(
        "Topics with fewer than "
        "5 questions:",
        len(low_frequency)
    )

    if len(low_frequency) > 0:
        print(low_frequency.to_string())


# ============================================================
# FINISHED
# ============================================================

print("\n======================================")
print("INSPECTION COMPLETE")
print("======================================")

print(
    "\nNo dataset files were modified."
)