"""Deterministic visual and command checks for the mentor learning matrix."""
import pytest
from visual_learning.engine import build_visual
from visual_learning.interaction_rendering import render_interactive
from visual_learning.visual_elements import build_context
from visual_learning.visual_commands import parse_visual_command, visual_speech_phrases
from visual_learning.teaching_diagrams import linear_states
from visual_learning.algorithms import search_states

MATRIX=[
 ("Plot y = x² - 4. Show roots, vertex and tangent at x = 1.","function"),
 ("Ohm's law for a 12 V battery with a 6 ohm resistor.","ohm"),
 ("Draw a free-body diagram of a box pushed across a rough surface.","free_body"),
 ("Explain ethanol.","molecule"),
 ("Balance H2 + O2 -> H2O.","chemical_equation"),
 ("Explain photosynthesis.","photosynthesis"),
 ("Draw the human nervous system.","anatomy"),
 ("In [2, 4, 6, 8, 10, 12, 14], find the number 10 using binary search.","binary_search"),
 ("Find 9 using linear search in [1, 4, 9, 2].","linear_search"),
]

@pytest.mark.parametrize("question,kind",MATRIX)
def test_mentor_visual_and_commands(question,kind):
    result=build_visual(question)
    assert result.status=="ready",result.reason
    assert result.spec.kind==kind
    context=build_context(result.spec)
    assert context.elements
    view=context.views[0][0]
    element=context.available(view)[0]
    cmd=parse_visual_command("Highlight "+element.name,context,view)
    assert cmd.valid
    assert parse_visual_command("Clear highlights",context,view,cmd.selected).valid
    assert "highlight" in " ".join(visual_speech_phrases(context,view))
    rendered=render_interactive(result.spec,0,cmd.selected)
    assert rendered.png.startswith(bytes([137])+b"PNG") and b"<svg" in rendered.svg
    assert rendered.regions

def test_search_traces_and_navigation():
    binary=search_states([2,4,6,8,10,12,14],10)
    assert [s["mid"] for s in binary]==[3,5,4] and binary[-1]["found"]
    assert [s["index"] for s in linear_states([1,4,9,2],9)]==[0,1,2]
    assert linear_states([1,2],8)[-1]["index"] is None
    context=build_context(build_visual(MATRIX[-1][0]).spec)
    assert parse_visual_command("Show next step",context,"main").action=="next_frame"
    assert "show next step" in visual_speech_phrases(context,"main")

def test_unsupported_force_and_unsorted_binary():
    assert build_visual("Draw a free-body diagram of a box on an incline.").status=="unsupported"
    assert build_visual("Find 2 using binary search in [3, 2, 1].").status=="unsupported"

def test_balancing_preserves_species():
    from visual_learning.chemistry import balance_simple_equation,parse_equation
    equation=balance_simple_equation("Balance H2 + O2 -> H2O")
    assert equation=="2H2 + O2 -> 2H2O"
    assert parse_equation(equation)["atoms"]=={"H":4,"O":2}

def test_relationships_require_matching_answer():
    from visual_learning.relationship_diagram import validate_diagram,render_diagram
    answer=dict(concept="Light supplies energy.",steps=[],final_answer="")
    plan=dict(nodes=["Light","energy"],edges=[{"from":0,"to":1,"relation":"supplies","quote":"Light supplies energy."}])
    checked=validate_diagram(plan,answer)
    assert checked and b"<svg" in render_diagram(checked)
    plan["edges"][0]["quote"]="Light creates matter."
    assert validate_diagram(plan,answer) is None


def test_truncated_generation_retries_once():
    import json
    from universal_tutor import generate_tutor_answer
    from ollama_client import OllamaTruncatedError
    class Client:
        calls=0
        def generate(self,*args,**kwargs):
            self.calls+=1
            if self.calls==1:raise OllamaTruncatedError("{",{})
            return json.dumps(dict(concept="A sound wave needs a medium.",steps=[],
                final_answer="Sound cannot travel in a vacuum.",status="ok",uncertainty=""))
    client=Client()
    result=generate_tutor_answer("Does sound travel in a vacuum?",client=client,grounding=False)
    assert client.calls==2 and result["status"]=="ok"


def test_computed_work_matches_visual():
    from verified_learning_work import apply_verified_work
    answer=dict(status="ok",steps=["Incorrect invented comparison."],final_answer="Wrong")
    assert apply_verified_work(MATRIX[-2][0],answer)
    assert "index 4" in answer["final_answer"] and len(answer["steps"])==3
    assert apply_verified_work("Balance H2 + O2 -> H2O.",answer)
    assert "2H2 + O2 -> 2H2O" in answer["final_answer"]


def test_streamlit_submission_matches_rendered_question(monkeypatch):
    from pathlib import Path
    from streamlit.testing.v1 import AppTest
    import universal_tutor
    from answer_quality import parse_answer
    import json
    seen=[]
    def answer(question,**kwargs):
        seen.append(question)
        return parse_answer(json.dumps(dict(concept="A geometry concept.",steps=["Consider its sides."],
            final_answer="Response to "+question,status="ok",uncertainty="")))
    monkeypatch.setattr(universal_tutor,"generate_tutor_answer",answer)
    app_path=Path(__file__).resolve().parents[1]/"01_educational_models/src/unified_classifier_app.py"
    app=AppTest.from_file(str(app_path)).run(timeout=45)
    for q in ("What is a triangle?","What is a square?"):
        app.text_area(key="question_input").input(q).run(timeout=45)
        app.button(key="submit_question").click().run(timeout=60)
        assert not app.exception
        result=app.session_state["workflow_result"]
        assert result.get("answer") is not None, str(result.get("error"))
        assert result["question"]==q and q in result["answer"]["final_answer"]
    assert seen==["What is a triangle?","What is a square?"]


@pytest.mark.parametrize("algorithm",["insertion","merge","quick"])
@pytest.mark.parametrize("descending",[False,True])
def test_additional_sort_traces(algorithm,descending):
    from visual_learning.algorithms import sort_states
    values=[4,1,4,-2,3]
    suffix=" descending" if descending else ""
    result=build_visual(f"Visualize {algorithm} sort for {values}{suffix}.")
    assert result.spec and result.spec.kind=="sorting"
    states=sort_states(values,algorithm,descending)
    assert states[0]==values and states[-1]==sorted(values,reverse=descending)
    assert all(sorted(s)==sorted(values) for s in states)


def test_followup_retries_repeated_prior_result():
    import json
    from universal_tutor import generate_tutor_answer
    class Client:
        calls=0
        def generate(self,*args,**kwargs):
            self.calls+=1
            final="Found 10 at zero-based index 4." if self.calls==1 else "All values in the left half are smaller than the target."
            return json.dumps(dict(concept="The array is sorted.",steps=[],final_answer=final,
                                   status="ok",uncertainty=""))
    client=Client()
    answer=generate_tutor_answer("Why can we discard the left half?",client=client,grounding=False,
        conversation=[dict(question="Find 10",answer="Found 10 at zero-based index 4.")])
    assert client.calls==2 and "smaller" in answer["final_answer"]
