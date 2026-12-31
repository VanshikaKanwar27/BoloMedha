"""Compare saved live outputs with the current reference rubric. No model calls."""
import argparse
import json
from pathlib import Path
from factual_reliability_cases import CASES
from evaluate_factual_reliability import score

def read(path):
    return {r["case"]:r for line in Path(path).read_text(encoding="utf-8").splitlines()
            if line.strip() for r in [json.loads(line)]}

def main():
    p=argparse.ArgumentParser()
    p.add_argument("baseline")
    p.add_argument("candidate")
    args=p.parse_args()
    a,b=read(args.baseline),read(args.candidate)
    totals=[0,0]
    for case in CASES:
        label=case[0]
        if label not in a or label not in b:
            raise SystemExit("Missing paired case: "+label)
        scores=[bool(r.get("answer") and score(case,r["answer"])["factual_pass"]) for r in (a[label],b[label])]
        totals=[x+int(y) for x,y in zip(totals,scores)]
        print(f"{label:12} {'PASS' if scores[0] else 'REVIEW':6} -> {'PASS' if scores[1] else 'REVIEW':6} "
              f"visual={bool(a[label].get('visual'))}/{bool(b[label].get('visual'))}")
    print(f"Rubric passes: {totals[0]}/{len(CASES)} -> {totals[1]}/{len(CASES)}")
    print("Rubric checks are heuristic. Review the saved answers for meaning and contradictions.")

if __name__=="__main__":
    main()
