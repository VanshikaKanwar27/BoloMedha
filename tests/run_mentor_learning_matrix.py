"""Run the nine mentor questions against the configured local Ollama model."""
import json
import sys
import time
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"01_educational_models"/"src"))
from test_mentor_learning_matrix import MATRIX
from universal_tutor import generate_tutor_answer
from visual_learning.engine import build_visual

def main():
    for question,expected in MATRIX:
        start=time.monotonic()
        try:
            answer=generate_tutor_answer(question)
            visual=build_visual(question)
            print(json.dumps(dict(question=question,expected_visual=expected,
                visual=visual.spec.kind if visual.spec else visual.status,
                status=answer.get("status"),seconds=round(time.monotonic()-start,1),
                concept=answer.get("concept"),steps=answer.get("steps"),
                final=answer.get("final_answer")),ensure_ascii=True),flush=True)
        except Exception as exc:
            print(json.dumps(dict(question=question,error=str(exc),seconds=round(time.monotonic()-start,1)),ensure_ascii=True),flush=True)

if __name__=="__main__":main()
