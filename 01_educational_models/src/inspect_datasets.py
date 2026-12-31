
import csv
from pathlib import Path

BASE = Path(__file__).resolve().parent.parent
DATA = BASE / "data"

print("=" * 60)
print("ROBOVAANI DATASET INVENTORY")
print("=" * 60)

for path in sorted(DATA.rglob("*.csv")):
    relative_path = path.relative_to(DATA)

    try:
        with open(
            path,
            "r",
            encoding="utf-8-sig",
            newline=""
        ) as file:
            reader = csv.DictReader(file)

            columns = reader.fieldnames or []
            count = sum(1 for row in reader)

        print(f"\nFILE: {relative_path}")
        print(f"QUESTIONS/ROWS: {count}")
        print(f"COLUMNS: {', '.join(columns)}")

    except Exception as error:
        print(f"\nERROR reading {relative_path}: {error}")

print("\n" + "=" * 60)
print("INVENTORY COMPLETE")
print("=" * 60)
