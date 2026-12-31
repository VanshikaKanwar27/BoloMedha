"""Run real local-model factual checks. Scores are rubric heuristics, not factual certification."""
import argparse
import json
import re
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "01_educational_models" / "src"))
sys.path.insert(0, str(Path(__file__).resolve().parent))
from factual_reliability_cases import CASES

def score(case, answer):
    text = " ".join([answer.get("concept", ""), *answer.get("steps", []), answer.get("final_answer", "")])
    text = re.sub(r"[{}$\\`]", "", text).replace("−", "-").replace("×", "*").lower()
    text = re.sub(r"\s+", " ", text)
    text = re.sub(r"(?<=\d)\s+(?=x\b)", "", text)
    required = [any(re.search(p, text, re.I) for p in group) for group in case[3]]
    contradictions = []
    for pattern in case[4]:
        for match in re.finditer(pattern, text, re.I):
            before=text[max(0,match.start()-20):match.start()]
            after=text[match.end():match.end()+20]
            if re.search(r"\b(?:not|never)\s+(?:the\s+)?$", before) or re.match(r"\s+(?:not|never)\b", after):
                continue
            contradictions.append(pattern)
            break
    return {"required": required, "contradictions": contradictions,
            "factual_pass": bool(all(required) and not contradictions and answer.get("status") == "ok")}

def main():
    parser=argparse.ArgumentParser()
    parser.add_argument("--output", required=True)
    parser.add_argument("--case", action="append", default=[])
    parser.add_argument("--no-grounding", action="store_true")
    parser.add_argument("--no-verify", action="store_true")
    args=parser.parse_args()
    from universal_tutor import generate_tutor_answer
    selected=[c for c in CASES if not args.case or c[0] in args.case]
    if not selected: parser.error("No matching cases")
    with open(args.output, "x", encoding="utf-8") as out:
        for case in selected:
            start=time.monotonic()
            history=([{"question":"Why do two negatives multiply to a positive?",
                       "answer":"Distributivity and additive inverses imply the product is positive."}]
                     if case[0]=="followup" else [])
            try:
                answer=generate_tutor_answer(case[1], conversation=history, grounding=not args.no_grounding, verify=not args.no_verify)
                row={"case":case[0],"question":case[1],"reference":case[2],
                     "answer":{k:answer.get(k) for k in ("concept","steps","final_answer","status","uncertainty")},
                     "score":score(case,answer),"visual":bool(answer.get("learning_visual") or answer.get("learning_plot")),
                     "grounding":answer.get("grounding",{}).get("status"),"verification":answer.get("verification")}
            except Exception as exc:
                row={"case":case[0],"error":str(exc),"score":{"factual_pass":False},"visual":False}
            row["seconds"]=round(time.monotonic()-start,1)
            out.write(json.dumps(row,ensure_ascii=True)+"\n");out.flush()
            print(case[0], "PASS" if row["score"]["factual_pass"] else "REVIEW", row["seconds"], flush=True)
if __name__ == "__main__":
    main()
