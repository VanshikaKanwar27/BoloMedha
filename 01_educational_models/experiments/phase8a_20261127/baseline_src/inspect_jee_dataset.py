from datasets import load_dataset
from collections import Counter

configs = [
    "physics",
    "chemistry",
    "mathematics",
]

for config in configs:

    print("\n" + "=" * 60)
    print(f"SUBJECT: {config.upper()}")
    print("=" * 60)

    dataset = load_dataset(
        "eQOURSE/jee-main-questions",
        config
    )

    train = dataset["train"]
    test = dataset["test"]

    print(f"Train rows: {len(train)}")
    print(f"Test rows : {len(test)}")
    print(f"Total     : {len(train) + len(test)}")

    combined = list(train) + list(test)

    topics = Counter(
        row["topic"] for row in combined
    )

    subtopics = Counter(
        row["subtopic"] for row in combined
    )

    difficulties = Counter(
        row["difficulty"] for row in combined
    )

    question_types = Counter(
        row["question_type"] for row in combined
    )

    print(f"\nNumber of topics: {len(topics)}")
    print(f"Number of subtopics: {len(subtopics)}")

    print("\nDifficulty distribution:")
    for name, count in difficulties.items():
        print(f"  {name}: {count}")

    print("\nQuestion type distribution:")
    for name, count in question_types.items():
        print(f"  {name}: {count}")

    print("\nTopic distribution:")
    for name, count in topics.most_common():
        print(f"  {name}: {count}")