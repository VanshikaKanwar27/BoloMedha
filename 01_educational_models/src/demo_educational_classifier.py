
from pathlib import Path
import joblib

BASE = Path(__file__).resolve().parent.parent
MODELS = BASE / "models"

print("=" * 55)
print("BoloMedha EDUCATIONAL AI - LIVE CLASSIFICATION DEMO")
print("=" * 55)

# Load existing trained models
subject_model = joblib.load(
    MODELS / "mmlu_subject_classifier_balanced.joblib"
)

physics_model = joblib.load(
    MODELS / "jee_physics_topic_balanced.joblib"
)

math_model = joblib.load(
    MODELS / "jee_math_topic_balanced_logistic_regression.joblib"
)

difficulty_model = joblib.load(
    MODELS / "jee_difficulty_balanced.joblib"
)

while True:
    question = input("\nEnter educational question (or exit): ").strip()

    if question.lower() == "exit":
        break

    if not question:
        print("Please enter a question.")
        continue

    subject = subject_model.predict([question])[0]
    difficulty = difficulty_model.predict([question])[0]

    print("\nPREDICTION RESULTS")
    print("-" * 35)
    print("Subject:", subject)
    print("Estimated difficulty:", difficulty)

    normalized = str(subject).lower()

    if "physics" in normalized:
        chapter = physics_model.predict([question])[0]
        print("Predicted chapter:", chapter)

    elif "math" in normalized:
        chapter = math_model.predict([question])[0]
        print("Predicted chapter:", chapter)

    else:
        print("Chapter: Not available for this subject")

    print("-" * 35)
