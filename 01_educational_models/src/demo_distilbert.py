
from pathlib import Path
import torch
from transformers import AutoTokenizer, AutoModelForSequenceClassification

BASE = Path(__file__).resolve().parent.parent
MODEL_PATH = BASE / "models" / "mmlu_distilbert"

tokenizer = AutoTokenizer.from_pretrained(MODEL_PATH)
model = AutoModelForSequenceClassification.from_pretrained(MODEL_PATH)
model.eval()

print("\nBoloMedha DISTILBERT LIVE DEMO")

while True:
    question = input("\nEnter question (or exit): ").strip()

    if question.lower() == "exit":
        break

    if not question:
        continue

    inputs = tokenizer(
        question,
        return_tensors="pt",
        truncation=True,
        max_length=256
    )

    with torch.no_grad():
        outputs = model(**inputs)
        probabilities = torch.softmax(outputs.logits, dim=-1)

    predicted_id = probabilities.argmax(dim=-1).item()
    confidence = probabilities[0, predicted_id].item()

    subject = model.config.id2label[predicted_id]

    print("\nPredicted Subject:", subject)
    print(f"Confidence: {confidence * 100:.2f}%")
