"""Attach independently computed work for supported explicit student inputs."""
import re

def apply_verified_work(question,answer):
    if answer.get("status")!="ok":return None
    if re.search(r"\b(?:binary|linear)\s*search\b",question,re.I) and "[" in question:
        from visual_learning.algorithms import build_algorithm,search_states
        from visual_learning.teaching_diagrams import linear_states
        from visual_learning.specs import VisualError
        try:
            spec=build_algorithm(question)
            if spec.kind not in ("binary_search","linear_search"):return None
            d=spec.data;values=d["values"];target=d["target"]
            states=search_states(values,target) if spec.kind=="binary_search" else linear_states(values,target)
            steps=[];found=None
            for state in states:
                i=state["mid"] if spec.kind=="binary_search" else state["index"]
                if i is None:break
                value=values[i]
                if spec.kind=="binary_search":
                    prefix=f"Interval [{state['lo']}, {state['hi']}], middle index {i}: "
                else:prefix=f"Index {i}: "
                if value==target:
                    steps.append(prefix+f"{value:g} equals {target:g}.");found=i;break
                if spec.kind=="binary_search":
                    direction="Search the right half." if value<target else "Search the left half."
                else:direction="Continue to the next element."
                steps.append(prefix+f"{value:g} does not equal {target:g}. "+direction)
            answer["steps"]=steps
            answer["final_answer"]=(f"Found {target:g} at zero-based index {found}." if found is not None else f"{target:g} is not in the array.")
            return "computed search trace"
        except (VisualError,ValueError,TypeError):return None
    if re.search(r"\bbalanc\w*\b",question,re.I) and re.search(r"->|→|⇌|<=>",question):
        from visual_learning.chemistry import balance_simple_equation,parse_equation
        from visual_learning.specs import VisualError
        try:
            equation=balance_simple_equation(question)
            data=parse_equation(equation)
            answer["steps"]=["Choose coefficients so each element has the same atom count on both sides.",
                "The resulting atom counts on each side are "+", ".join(f"{e}: {n}" for e,n in sorted(data["atoms"].items()))+"."]
            answer["final_answer"]="Balanced equation: "+equation+"."
            return "computed element balance"
        except (VisualError,ValueError,TypeError):return None
    return None
