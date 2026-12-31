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
    / "topic"
    / "jee_topic_normalized.csv"
)

OUTPUT_DIR = (
    BASE_DIR
    / "data"
    / "jee"
    / "topic"
    / "clean"
)

OUTPUT_DIR.mkdir(
    parents=True,
    exist_ok=True,
)


# ============================================================
# SETTINGS
# ============================================================

SUBJECTS = [
    "Mathematics",
    "Physics",
]

MIN_TOTAL_EXAMPLES = 10
MIN_TEST_EXAMPLES = 2


# ============================================================
# HELPERS
# ============================================================

def normalize_question(text):
    """Normalize text only for exact duplicate detection."""

    text = str(text).strip().lower()

    text = re.sub(
        r"\s+",
        " ",
        text,
    )

    return text


def is_noninformative_question(text):
    """
    Remove questions where the text contains essentially
    no useful information without the missing image.
    """

    if pd.isna(text):
        return True

    text = str(text).strip()

    if not text:
        return True

    # Remove image marker temporarily
    without_image = re.sub(
        r"\[image\]",
        " ",
        text,
        flags=re.IGNORECASE,
    )

    # Extract alphanumeric words
    words = re.findall(
        r"[A-Za-z0-9]+",
        without_image,
    )

    # If an image marker exists and <= 3 useful words remain,
    # the question is treated as non-informative.
    has_image = bool(
        re.search(
            r"\[image\]",
            text,
            flags=re.IGNORECASE,
        )
    )

    if has_image and len(words) <= 3:
        return True

    return False


# ============================================================
# LOAD
# ============================================================

df = pd.read_csv(INPUT_PATH)

df = df[
    df["subject"].isin(SUBJECTS)
].copy()

print("======================================")
print("JEE TOPIC FINAL CLEANING")
print("======================================")

print(f"\nStarting rows: {len(df)}")


# ============================================================
# REMOVE NON-INFORMATIVE QUESTIONS
# ============================================================

noninformative_mask = (
    df["question"]
    .apply(is_noninformative_question)
)

removed_noninformative = (
    noninformative_mask.sum()
)

df = df[
    ~noninformative_mask
].copy()

print(
    "Removed missing/image-only/"
    "non-informative questions:",
    removed_noninformative,
)


# ============================================================
# NORMALIZE FOR DUPLICATE DETECTION
# ============================================================

df["question_normalized"] = (
    df["question"]
    .apply(normalize_question)
)


# ============================================================
# PROCESS DUPLICATE GROUPS
# ============================================================

rows_to_remove = set()

conflicting_groups = 0
conflicting_rows = 0

cross_split_same_label_groups = 0
train_only_same_label_groups = 0
test_only_same_label_groups = 0


duplicate_groups = (
    df[
        df["question_normalized"]
        .duplicated(keep=False)
    ]
    .groupby("question_normalized")
)


for _, group in duplicate_groups:

    topics = (
        group["topic"]
        .dropna()
        .unique()
    )

    splits = (
        group["original_split"]
        .dropna()
        .unique()
    )

    # --------------------------------------------------------
    # CONFLICTING TOPIC LABELS
    # --------------------------------------------------------

    if len(topics) > 1:

        conflicting_groups += 1
        conflicting_rows += len(group)

        rows_to_remove.update(
            group.index.tolist()
        )

        continue


    # --------------------------------------------------------
    # SAME TOPIC, CROSS TRAIN / TEST
    # --------------------------------------------------------

    if (
        "train" in splits
        and "test" in splits
    ):

        cross_split_same_label_groups += 1

        train_rows = group[
            group["original_split"] == "train"
        ]

        test_rows = group[
            group["original_split"] == "test"
        ]

        # Remove ALL training copies
        rows_to_remove.update(
            train_rows.index.tolist()
        )

        # Keep one test copy
        if len(test_rows) > 1:

            rows_to_remove.update(
                test_rows.index.tolist()[1:]
            )

        continue


    # --------------------------------------------------------
    # SAME TOPIC, TRAIN ONLY
    # --------------------------------------------------------

    if (
        len(splits) == 1
        and splits[0] == "train"
    ):

        train_only_same_label_groups += 1

        rows_to_remove.update(
            group.index.tolist()[1:]
        )

        continue


    # --------------------------------------------------------
    # SAME TOPIC, TEST ONLY
    # --------------------------------------------------------

    if (
        len(splits) == 1
        and splits[0] == "test"
    ):

        test_only_same_label_groups += 1

        rows_to_remove.update(
            group.index.tolist()[1:]
        )


# ============================================================
# REMOVE DUPLICATES
# ============================================================

df_clean = df.drop(
    index=list(rows_to_remove)
).copy()


print("\nDuplicate cleaning:")

print(
    "Conflicting-topic groups removed:",
    conflicting_groups,
)

print(
    "Rows in conflicting-topic groups:",
    conflicting_rows,
)

print(
    "Same-label cross train/test groups:",
    cross_split_same_label_groups,
)

print(
    "Same-label train-only groups:",
    train_only_same_label_groups,
)

print(
    "Same-label test-only groups:",
    test_only_same_label_groups,
)

print(
    "Total rows removed during duplicate cleaning:",
    len(rows_to_remove),
)


# ============================================================
# VERIFY DUPLICATES
# ============================================================

remaining_duplicates = (
    df_clean[
        "question_normalized"
    ]
    .duplicated(
        keep=False
    )
    .sum()
)

print(
    "\nRemaining exact normalized duplicate rows:",
    remaining_duplicates,
)


# ============================================================
# VERIFY TRAIN / TEST OVERLAP
# ============================================================

train_questions = set(
    df_clean.loc[
        df_clean["original_split"] == "train",
        "question_normalized",
    ]
)

test_questions = set(
    df_clean.loc[
        df_clean["original_split"] == "test",
        "question_normalized",
    ]
)

overlap = (
    train_questions
    & test_questions
)

print(
    "Train/test exact question overlap:",
    len(overlap),
)


# ============================================================
# DETERMINE ELIGIBLE TOPICS
# ============================================================

eligible_parts = []

print("\n")
print("======================================")
print("FINAL TOPIC ELIGIBILITY")
print("======================================")


for subject in SUBJECTS:

    subject_df = df_clean[
        df_clean["subject"] == subject
    ].copy()

    total_counts = (
        subject_df["topic"]
        .value_counts()
    )

    test_counts = (
        subject_df[
            subject_df["original_split"] == "test"
        ]["topic"]
        .value_counts()
    )

    stats = pd.DataFrame({
        "total": total_counts,
        "test": test_counts,
    }).fillna(0)

    stats["test"] = (
        stats["test"]
        .astype(int)
    )

    stats["eligible"] = (
        (stats["total"] >= MIN_TOTAL_EXAMPLES)
        &
        (stats["test"] >= MIN_TEST_EXAMPLES)
    )

    stats = stats.sort_values(
        "total",
        ascending=False,
    )

    print("\n")
    print("=" * 60)
    print(subject.upper())
    print("=" * 60)

    print(stats.to_string())

    eligible_topics = (
        stats[
            stats["eligible"]
        ]
        .index
        .tolist()
    )

    subject_eligible = subject_df[
        subject_df["topic"].isin(
            eligible_topics
        )
    ].copy()

    eligible_parts.append(
        subject_eligible
    )

    print(
        f"\nEligible topics: "
        f"{len(eligible_topics)}"
    )

    print(
        f"Eligible questions: "
        f"{len(subject_eligible)}"
    )


# ============================================================
# FINAL EXPERIMENT DATASET
# ============================================================

final_df = pd.concat(
    eligible_parts,
    ignore_index=True,
)


# Remove helper column from saved version
final_df = final_df.drop(
    columns=["question_normalized"]
)


print("\n")
print("======================================")
print("FINAL DATASET")
print("======================================")

print(
    f"Total rows: "
    f"{len(final_df)}"
)

print("\nBy subject:")

print(
    final_df["subject"]
    .value_counts()
    .to_string()
)

print("\nBy original split:")

print(
    final_df["original_split"]
    .value_counts()
    .to_string()
)


# ============================================================
# SAVE
# ============================================================

FULL_CLEAN_PATH = (
    OUTPUT_DIR
    / "jee_topic_clean_before_eligibility.csv"
)

FINAL_PATH = (
    OUTPUT_DIR
    / "jee_topic_final.csv"
)

TRAIN_PATH = (
    OUTPUT_DIR
    / "train_original.csv"
)

TEST_PATH = (
    OUTPUT_DIR
    / "test.csv"
)


df_clean.drop(
    columns=["question_normalized"]
).to_csv(
    FULL_CLEAN_PATH,
    index=False,
)


final_df.to_csv(
    FINAL_PATH,
    index=False,
)


final_df[
    final_df["original_split"] == "train"
].to_csv(
    TRAIN_PATH,
    index=False,
)


final_df[
    final_df["original_split"] == "test"
].to_csv(
    TEST_PATH,
    index=False,
)


print("\n======================================")
print("SAVED")
print("======================================")

print(FULL_CLEAN_PATH)
print(FINAL_PATH)
print(TRAIN_PATH)
print(TEST_PATH)
