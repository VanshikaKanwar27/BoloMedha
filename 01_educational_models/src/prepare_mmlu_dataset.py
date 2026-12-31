from pathlib import Path

import pandas as pd
from datasets import load_dataset


BASE_DIR = Path(__file__).resolve().parent.parent
OUTPUT_DIR = BASE_DIR / "data" / "mmlu"

OUTPUT_DIR.mkdir(parents=True, exist_ok=True)


SUBJECTS = {
    "high_school_mathematics": "Mathematics",
    "high_school_physics": "Physics",
    "high_school_chemistry": "Chemistry",
    "high_school_biology": "Biology",
    "high_school_computer_science": "Computer Science",
}


all_rows = []


print("\nPreparing RoboVaani MMLU educational dataset...\n")


for mmlu_subject, clean_subject in SUBJECTS.items():

    print(f"Loading: {mmlu_subject}")

    dataset = load_dataset(
        "cais/mmlu",
        mmlu_subject,
    )

    for split_name in ["dev", "validation", "test"]:

        split = dataset[split_name]

        print(
            f"  {split_name}: {len(split)} questions"
        )

        for row in split:

            all_rows.append(
                {
                    "question": row["question"],
                    "subject": clean_subject,
                    "original_subject": row["subject"],
                    "split": split_name,
                }
            )


df = pd.DataFrame(all_rows)


print("\n===================================")
print("COMBINED DATASET SUMMARY")
print("===================================")

print(f"\nTotal questions: {len(df)}")

print("\nQuestions per subject:")
print(df["subject"].value_counts())

print("\nQuestions per original split:")
print(df["split"].value_counts())

print("\nMissing values:")
print(df.isnull().sum())

print("\nDuplicate questions:")
print(df["question"].duplicated().sum())


output_path = OUTPUT_DIR / "mmlu_5_subjects.csv"

df.to_csv(
    output_path,
    index=False,
)


print("\nDataset saved successfully:")
print(output_path)

print("\nFirst 5 records:")
print(df.head().to_string(index=False))