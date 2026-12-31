"""Opt-in live Ollama smoke checks. Run from the repository root."""
import json
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "01_educational_models" / "src"))
from universal_tutor import generate_tutor_answer
from visual_learning.dynamic_visual import render_dynamic_visual

CASES = [
    ("math", "Why does multiplying two negative numbers give a positive number?"),
    ("physics", "Why does a spinning bicycle wheel resist a change in orientation?"),
    ("chemistry", "Why does salt dissolve in water but sand usually does not?"),
    ("biology", "How do plants regulate water loss on a hot day?"),
    ("computing", "Explain how a hash table stores items using a simple analogy."),
    ("general", "What is the capital of Bhutan, and why is it historically significant?"),
    ("everyday", "Why does bread become stale even when it is sealed?"),
    ("cross", "How are musical harmonics related to the physics of waves?"),
    ("informal", "why do stars twinkl but planets mostly dont?"),
    ("process", "Explain the stages of how a refrigerator removes heat."),
    ("comparison", "Compare a monarchy and a republic in simple terms."),
]

def main():
    failures = 0
    for label, question in CASES + [("followup", "Give a simpler example.")]:
        history = ([{"question": "Why do two negatives multiply to a positive?",
                     "answer": "Distributivity explains the sign rule."}]
                   if label == "followup" else [])
        started = time.monotonic()
        try:
            answer = generate_tutor_answer(question, conversation=history)
            visual = answer.get("learning_visual")
            if visual:
                render_dynamic_visual(visual)
            passed = answer.get("status") == "ok" and bool(visual)
            failures += int(not passed)
            print(json.dumps({"case": label, "pass": passed, "status": answer.get("status"),
                "visual": visual and visual["layout"], "answer": answer.get("final_answer"),
                "seconds": round(time.monotonic() - started, 1)}, ensure_ascii=True), flush=True)
        except Exception as exc:
            failures += 1
            print(json.dumps({"case": label, "error": str(exc)}, ensure_ascii=True), flush=True)
    print(f"Checks needing review: {failures}", flush=True)
    return int(bool(failures))

if __name__ == "__main__":
    raise SystemExit(main())
