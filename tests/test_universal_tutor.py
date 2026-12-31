"""Focused tests for the universal route and grounded visual plans."""
import json
import sys
from pathlib import Path
import xml.etree.ElementTree as ET

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "01_educational_models" / "src"))
from universal_tutor import generate_tutor_answer
from visual_learning.dynamic_visual import validate_plan, render_dynamic_visual
from workflow import run_workflow

class LocalStub:
    def __init__(self):
        self.prompt = ""
    def generate(self, prompt, **kwargs):
        self.prompt = prompt
        return json.dumps({"concept":"A sealed loaf can still lose freshness.",
            "steps":["Starch molecules reorganize as bread cools."],
            "final_answer":"This process is called staling.", "uncertainty":"",
            "status":"ok", "visual":{"layout":"process","excerpts":[
            "Starch molecules reorganize as bread cools.","This process is called staling."]}})

def test_unknown_topic_and_context_reach_model():
    client = LocalStub()
    result = generate_tutor_answer("why does bredd go stale?", client=client,
                                   conversation=[{"question":"What is bread?","answer":"A baked food."}])
    assert result["status"] == "ok"
    assert result["learning_visual"]["layout"] == "process"
    assert "why does bredd go stale?" in client.prompt
    assert "A baked food." in client.prompt

def test_visual_grounding_and_svg():
    answer={"concept":"A & B","steps":["One follows two."],"final_answer":"Done."}
    plan=validate_plan({"layout":"comparison","excerpts":["A & B","Done."]},answer)
    assert plan
    ET.fromstring(render_dynamic_visual(plan))
    assert validate_plan({"layout":"process","excerpts":["A & B","Invented fact"]},answer) is None
    assert validate_plan({"layout":"unknown","excerpts":["A & B","Done."]},answer) is None

def test_universal_workflow_does_not_require_classifier():
    state={}
    result=run_workflow("What is the capital of Bhutan?", None,
        lambda q: {"status":"ok","final_answer":q}, state, universal=True)
    assert result["answer"]["status"]=="ok"
    assert result["classification"] is None


def test_invalid_model_plan_falls_back_to_answer_excerpts():
    from visual_learning.dynamic_visual import plan_from_answer
    answer={"concept":"Heat moves.", "steps":["Energy leaves the warmer object."],
            "final_answer":"The cooler object gains energy."}
    plan=plan_from_answer(answer)
    assert plan and plan["layout"]=="concept_map"
    ET.fromstring(render_dynamic_visual(plan))


def test_missing_final_uses_only_generated_text():
    from universal_tutor import _complete_fields
    result=_complete_fields({"concept":"Heat moves.","steps":["First step.","Last step."],"status":"ok"})
    assert result["final_answer"]=="Last step."
    assert result["steps"]==["First step."]


def test_plot_requires_an_explicit_supported_expression():
    from visual_learning.grounded_plot import grounded_plot
    answer={"concept":"The function is y=x^2+1.","steps":[],"final_answer":"A parabola."}
    assert grounded_plot({"layout":"plot","equation":"y=x^2+1"}, "", answer)
    assert grounded_plot({"layout":"plot","equation":"y=x^2"}, "", answer) is None
    assert grounded_plot({"layout":"plot","equation":"y=unknown(x)"}, "y=unknown(x)", answer) is None


def test_explicit_visual_format_does_not_change_answer():
    from visual_learning.dynamic_visual import requested_layout
    answer={"concept":"A cycle.","steps":["Compress the gas.","Cool the gas."],"final_answer":"Repeat."}
    plan={"layout":"concept_map","excerpts":["A cycle.","Repeat."]}
    result=requested_layout("Explain the stages.",answer,plan)
    assert result["layout"]=="process"
    assert result["excerpts"]==["Compress the gas.","Cool the gas."]
    assert answer["final_answer"]=="Repeat."


def test_explicit_plot_request_survives_model_layout_choice():
    from visual_learning.grounded_plot import grounded_plot
    spec=grounded_plot({"layout":"concept_map"}, "Plot y=x^2+1", {"concept":"A parabola."})
    assert spec and spec.kind=="function"
