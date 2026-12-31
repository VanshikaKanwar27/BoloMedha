from pathlib import Path

import pandas as pd


# ============================================================
# PATHS
# ============================================================

BASE_DIR = Path(__file__).resolve().parent.parent

INPUT_PATH = (
    BASE_DIR
    / "data"
    / "jee"
    / "jee_master.csv"
)

OUTPUT_DIR = (
    BASE_DIR
    / "data"
    / "jee"
    / "topic"
)

OUTPUT_DIR.mkdir(
    parents=True,
    exist_ok=True,
)

OUTPUT_PATH = (
    OUTPUT_DIR
    / "jee_topic_normalized.csv"
)


# ============================================================
# LOAD DATA
# ============================================================

print("Loading JEE master dataset...")

df = pd.read_csv(INPUT_PATH)

print(f"Starting rows: {len(df)}")


# ============================================================
# REMOVE MISSING QUESTIONS / TOPICS
# ============================================================

df = df[
    df["question"].notna()
].copy()

df["question"] = (
    df["question"]
    .astype(str)
    .str.strip()
)

df = df[
    df["question"] != ""
].copy()


df = df[
    df["topic_raw"].notna()
].copy()

df["topic_raw"] = (
    df["topic_raw"]
    .astype(str)
    .str.strip()
)

df = df[
    df["topic_raw"] != ""
].copy()


print(
    "Rows with usable question + topic:",
    len(df)
)


# ============================================================
# START WITH ORIGINAL TOPIC
# ============================================================

df["topic"] = df["topic_raw"]


# ============================================================
# MATHEMATICS NORMALIZATION
# ============================================================

math_map = {

    "sets":
        "Sets",

    "Differcntiation":
        "Differentiation",

    "Differential Equation":
        "Differential equation",

    "Thoery of equation":
        "Theory of Equations",

    "Pemutation and combination":
        "Permutations and Combinations",

    "Sequence & Series":
        "Sequences and Series",

    "Three dimension":
        "3D",

    "Application of derivative":
        "Application of derivatives",

    "Limit":
        "Limits",

    "Matrix":
        "Matrix and determinants",

    "Matrix and determinant":
        "Matrix and determinants",

    "Integration":
        "Integrals",
}


# ============================================================
# PHYSICS NORMALIZATION
# ============================================================

physics_map = {

    "Center of mass":
        "Centre of Mass",

    "Electronic device":
        "Electronic devices",

    "electronic device":
        "Electronic devices",

    "Thermodynamic":
        "Thermodynamics",

    "Kinetic theory of gases":
        "Kinetic Theory of Gases",

    "Kinetic theory of gasses":
        "Kinetic Theory of Gases",

    "Nuclear physics":
        "Nuclear Physics",

    "Atomic physics":
        "Atomic Physics",

    "Electric current":
        "Current Electricity",

    "Capacitor":
        "Capacitance",

    "Magnetics":
        "Magnetism",

    "Mangetism":
        "Magnetism",

    "Electromagnetic induction":
        "EMI",

    "Wave on string":
        "Wave on a string",

    "Magnetic effects of current":
        "Magnetic effect of current",

    "System of particle":
        "System of particles",

    "Mechanical property of solids":
        "Mechanical properties of solid",
}


# ============================================================
# CHEMISTRY NORMALIZATION
# ============================================================

chemistry_map = {

    "IUPAC Nomenclature and Structural Isomerism":
        "IUPAC and Structural Isomerism",

    "Mole concept":
        "Mole Concept",

    "Periodic table":
        "Periodic Table",

    "P-block":
        "P-Block",

    "S-block":
        "S-Block",
}


# ============================================================
# APPLY SUBJECT-SPECIFIC MAPS
# ============================================================

math_mask = (
    df["subject"] == "Mathematics"
)

physics_mask = (
    df["subject"] == "Physics"
)

chemistry_mask = (
    df["subject"] == "Chemistry"
)


df.loc[
    math_mask,
    "topic",
] = (
    df.loc[
        math_mask,
        "topic",
    ]
    .replace(math_map)
)


df.loc[
    physics_mask,
    "topic",
] = (
    df.loc[
        physics_mask,
        "topic",
    ]
    .replace(physics_map)
)


df.loc[
    chemistry_mask,
    "topic",
] = (
    df.loc[
        chemistry_mask,
        "topic",
    ]
    .replace(chemistry_map)
)


# ============================================================
# NORMALIZE WHITESPACE
# ============================================================

df["topic"] = (
    df["topic"]
    .astype(str)
    .str.strip()
    .str.replace(
        r"\s+",
        " ",
        regex=True,
    )
)


# ============================================================
# REPORT
# ============================================================

print("\n======================================")
print("NORMALIZED TOPIC DATASET")
print("======================================")

print(
    f"\nTotal usable rows: "
    f"{len(df)}"
)

print(
    "Raw unique topic labels:",
    df["topic_raw"].nunique()
)

print(
    "Normalized unique topic labels:",
    df["topic"].nunique()
)


for subject in sorted(
    df["subject"].unique()
):

    subject_df = df[
        df["subject"] == subject
    ]

    print("\n")
    print("=" * 60)
    print(subject.upper())
    print("=" * 60)

    print(
        f"Questions: "
        f"{len(subject_df)}"
    )

    print(
        f"Normalized topics: "
        f"{subject_df['topic'].nunique()}"
    )

    print("\nTopic counts:")

    print(
        subject_df["topic"]
        .value_counts()
        .to_string()
    )


# ============================================================
# CLASS-SIZE ANALYSIS
# ============================================================

print("\n")
print("======================================")
print("CLASS SIZE ANALYSIS")
print("======================================")

for subject in sorted(
    df["subject"].unique()
):

    counts = (
        df.loc[
            df["subject"] == subject,
            "topic",
        ]
        .value_counts()
    )

    print(f"\n{subject}")

    print(
        "Topics with >= 20 questions:",
        (counts >= 20).sum()
    )

    print(
        "Topics with >= 10 questions:",
        (counts >= 10).sum()
    )

    print(
        "Topics with >= 5 questions:",
        (counts >= 5).sum()
    )

    print(
        "Topics with < 5 questions:",
        (counts < 5).sum()
    )


# ============================================================
# SAVE
# ============================================================

columns_to_save = [
    "question_id",
    "question",
    "subject",
    "topic_raw",
    "topic",
    "subtopic_raw",
    "original_split",
    "source_paper",
]

output_df = df[
    columns_to_save
].copy()

output_df.to_csv(
    OUTPUT_PATH,
    index=False,
)


print("\n======================================")
print("SAVED")
print("======================================")

print(OUTPUT_PATH)
