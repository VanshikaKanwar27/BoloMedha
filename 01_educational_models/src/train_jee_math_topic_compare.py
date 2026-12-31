
from pathlib import Path
import pandas as pd
import joblib

from sklearn.pipeline import Pipeline
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.neural_network import MLPClassifier
from sklearn.metrics import accuracy_score, f1_score

BASE = Path(__file__).resolve().parent.parent

DATA = BASE / "data/jee/topic/clean/splits/mathematics"
MODELS = BASE / "models"
RESULTS = BASE / "results"

MODELS.mkdir(parents=True, exist_ok=True)
RESULTS.mkdir(parents=True, exist_ok=True)

train = pd.read_csv(DATA / "train.csv")
val = pd.read_csv(DATA / "validation.csv")

X_train = train["question"].fillna("")
y_train = train["topic"]

X_val = val["question"].fillna("")
y_val = val["topic"]

experiments = {
    "balanced_logistic_regression": LogisticRegression(
        max_iter=2000,
        class_weight="balanced",
        random_state=42
    ),
    "mlp": MLPClassifier(
        hidden_layer_sizes=(64,),
        max_iter=300,
        early_stopping=True,
        random_state=42
    )
}

results = []

for name, classifier in experiments.items():
    print(f"\nTraining: {name}")

    model = Pipeline([
        ("tfidf", TfidfVectorizer(
            ngram_range=(1, 2),
            max_features=10000,
            sublinear_tf=True
        )),
        ("classifier", classifier)
    ])

    model.fit(X_train, y_train)
    predictions = model.predict(X_val)

    accuracy = accuracy_score(y_val, predictions)
    macro_f1 = f1_score(
        y_val, predictions,
        average="macro",
        zero_division=0
    )
    weighted_f1 = f1_score(
        y_val, predictions,
        average="weighted",
        zero_division=0
    )

    results.append({
        "model": name,
        "accuracy": accuracy,
        "macro_f1": macro_f1,
        "weighted_f1": weighted_f1
    })

    joblib.dump(
        model,
        MODELS / f"jee_math_topic_{name}.joblib"
    )

    print(f"Accuracy: {accuracy:.4f}")
    print(f"Macro F1: {macro_f1:.4f}")
    print(f"Weighted F1: {weighted_f1:.4f}")

summary = pd.DataFrame(results)

summary.to_csv(
    RESULTS / "jee_math_topic_comparison.csv",
    index=False
)

print("\nMATHEMATICS MODEL COMPARISON")
print(summary.to_string(index=False))
print("\nModels and results saved.")
