"""Regression tests for grounding and limited deterministic verification."""
import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"01_educational_models"/"src"))
from tutor_grounding import retrieve_concepts, citation_check
from tutor_verification import linear_check, example_check, verify_answer, visual_check

def test_retrieval_is_relevant_and_attributed():
    rows=retrieve_concepts("Why does bread become stale even when sealed?")
    assert rows[0]["id"]=="bread-staling"
    assert rows[0]["url"].startswith("https://")
    assert not retrieve_concepts("zqxv zqxv")

def test_followup_retrieval_uses_context():
    rows=retrieve_concepts("Give a simpler example.",[{"question":"Why does bread go stale?"}])
    assert rows and rows[0]["id"]=="bread-staling"

def test_citation_membership():
    rows=retrieve_concepts("bread staling")
    assert not citation_check("[S1]",rows)
    assert citation_check("[S9]",rows)
    assert citation_check("https://example.invalid",rows)

def test_linear_and_arithmetic_checks():
    assert linear_check("Solve 2x + 3 = 11.","x = 4.")["valid"]
    assert not linear_check("Solve 2x + 3 = 11.","x = 5.")["valid"]
    checks=verify_answer("Calculate",{"concept":"Check arithmetic.","steps":[],"final_answer":"2 + 2 = 5"})
    assert any(not c["valid"] for c in checks)

def test_arithmetic_examples_are_bounded():
    q=">>> add(2, 3)\n5"
    fence=chr(96)*3
    good=fence+"python\ndef add(a,b):\n    return a+b\n"+fence
    bad=fence+"python\ndef add(a,b):\n    return a-b\n"+fence
    assert example_check(q,good)["valid"]
    assert not example_check(q,bad)["valid"]
    assert example_check(q,good.replace("a+b","print(a)")) is None

def test_plot_vertex_consistency():
    from visual_learning.specs import VisualSpec
    spec=VisualSpec.create("function","Plot","Plot",dict(expressions=["x^2+1"],domain=[-5,5],tangent=None,derivative=False))
    answer={"concept":"A parabola.","steps":[],"final_answer":"The vertex is (0, 2).","learning_plot":spec.to_json()}
    assert not visual_check("",answer)["valid"]
    answer["final_answer"]="The vertex is (0, 1)."
    assert visual_check("",answer)["valid"]

def test_explicit_steps_require_work_not_just_a_result():
    checks=verify_answer("Solve 2x + 3 = 11 and show the steps.",
                         {"concept":"A linear equation.","steps":[],"final_answer":"x = 4."})
    assert any(c["kind"]=="requested reasoning missing" and not c["valid"] for c in checks)

def test_failed_calculation_is_withheld():
    import json
    from universal_tutor import generate_tutor_answer
    class Wrong:
        def generate(self,*args,**kwargs):
            return json.dumps({"concept":"Solve the equation.","steps":["Subtract 3."],
                "final_answer":"x = 5","status":"ok","uncertainty":"",
                "visual":{"layout":"concept_map","indices":[0,1]}})
    result=generate_tutor_answer("Solve 2x + 3 = 11.",client=Wrong(),grounding=False)
    assert result["status"]=="uncertain"
    assert "x = 5" not in result["final_answer"]
    assert result["verification"]["status"]=="failed"

def test_unprovided_references_removed():
    from tutor_grounding import remove_unprovided_references
    result=remove_unprovided_references("[link](https://example.invalid) [S9] [S1]",
                                        [{"citation_id":"S1"}])
    assert "example.invalid" not in result and "[S9]" not in result and "[S1]" in result

def test_linear_tool_supplies_requested_work_for_correct_result():
    import json
    from universal_tutor import generate_tutor_answer
    class Direct:
        def generate(self,*args,**kwargs):
            return json.dumps({"concept":"A linear equation.","steps":[],"final_answer":"x = 4.",
                               "status":"ok","uncertainty":"","visual":{"layout":"concept_map","indices":[]}})
    result=generate_tutor_answer("Solve 2x + 3 = 11 and show the steps.",client=Direct(),grounding=False)
    assert result["status"]=="ok" and len(result["steps"])>=2
    assert result["verification"]["status"]=="passed_limited"


def test_explicit_scientific_contradictions():
    from tutor_verification import factual_consistency_check
    assert factual_consistency_check("Water has a partial positive charge on the oxygen atom.")
    assert not factual_consistency_check("Water has a partial negative charge on oxygen.")
    assert factual_consistency_check("The distance between consecutive nodes is one wavelength.")
    assert not factual_consistency_check("Consecutive nodes are half a wavelength apart.")

def test_harmonic_wavelength_relationship():
    from tutor_verification import factual_consistency_check
    assert factual_consistency_check("The wavelengths of the harmonics are integer multiples of this wavelength.")
    assert not factual_consistency_check("The wavelengths of the harmonics are fractions of the fundamental wavelength.")
