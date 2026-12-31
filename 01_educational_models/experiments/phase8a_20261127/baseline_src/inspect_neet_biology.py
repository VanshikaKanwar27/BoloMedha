
from datasets import load_dataset

DATASET_NAME = "sweatSmile/neet-biology-qa"

print("ROBOVAANI NEET BIOLOGY DATASET INSPECTION")

dataset = load_dataset(DATASET_NAME)

for split_name, data in dataset.items():
    print("\nSplit:", split_name)
    print("Total questions:", len(data))
    print("Columns:", data.column_names)

    if len(data) > 0:
        print("\nFirst question:")
        for key, value in data[0].items():
            print(f"{key}: {str(value)[:300]}")

print("\nInspection complete!")
