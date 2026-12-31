"""Universal explanation and voice integration checks."""
import xml.etree.ElementTree as ET
from unittest.mock import patch
import pytest
from visual_learning import build_visual
from visual_learning.learning_map import learning_nodes, render_learning_map
from answer_speech import answer_text, plain_text, synthesize, SpeechUnavailable
from universal_voice_ui import followup_question

CASES = [
    ("Mathematics", "Why is zero neither positive nor negative?",
     "Zero is the boundary between positive and negative numbers.",
     "Zero has no positive or negative sign."),
    ("Physics", "Why does a metal spoon feel colder than wood?",
     "Metal transfers heat more quickly than wood.",
     "The spoon can draw heat from your hand more quickly."),
    ("Chemistry", "Why does salt dissolve in water?",
     "Water molecules interact with the ions in salt.",
     "The ions spread through the water."),
    ("Biology", "Why do leaves appear green?",
     "Chlorophyll absorbs some wavelengths of light.",
     "Leaves reflect and transmit much of the green light."),
    ("Computer Science", "Why use recursion to solve a problem?",
     "A recursive solution calls itself on smaller inputs.",
     "A base case ends the calls."),
]


@pytest.mark.parametrize("subject,question,idea,result", CASES)
def test_universal_map_uses_only_explanation(subject, question, idea, result):
    answer = dict(status="ok", concept=idea, steps=[idea], final_answer=result)
    nodes = learning_nodes(question, answer)
    assert [n.text for n in nodes] == [question, idea, idea, result]
    svg = ET.fromstring(render_learning_map(nodes))
    assert svg.tag.endswith("svg")
    _, _, width, height = map(float, svg.attrib["viewBox"].split())
    for rect in svg.findall("{*}rect"):
        x, y = float(rect.get("x", 0)), float(rect.get("y", 0))
        assert x + float(rect.get("width")) <= width
        assert y + float(rect.get("height")) <= height


def test_specialist_remains_first():
    result = build_visual("Plot y = x^2 - 4")
    assert result.status == "ready" and result.spec.kind == "function"


def test_spoken_text_matches_student_view_and_followup_keeps_context():
    answer = dict(status="ok", concept="A concept.", steps=["A step."],
                  final_answer="The result.", uncertainty="")
    assert answer_text(answer) == "A concept.\n\nA step.\n\nThe result."
    question = followup_question("Original question", answer, "Why?")
    assert "Why?" in question and "Original question" in question
    assert "The result." in question
    with pytest.raises(ValueError):
        followup_question("Original", answer, "x" * 1801)


def test_speech_rejects_unavailable_language_and_empty_text():
    with pytest.raises(SpeechUnavailable):
        synthesize("Answer", "hi-Latn")
    with pytest.raises(SpeechUnavailable):
        synthesize("", "en")
    assert plain_text("**Answer**") == "Answer"


def test_universal_ui_and_followup():
    from streamlit.testing.v1 import AppTest
    app = AppTest.from_string("""
import streamlit as st
from visual_learning.learning_map import show_learning_map
from universal_voice_ui import show_followup
answer = dict(status='ok', concept='A key idea.', steps=['A step.'], final_answer='A result.')
show_learning_map('A question?', answer)
show_followup('A question?', answer)
""").run()
    assert not app.exception and len(app.image) == 1
    app.text_area(key="bm_followup_input").input("Why does that happen?")
    app.button(key="bm_ask_followup").click().run()
    assert not app.exception
    assert app.session_state["bm_regenerate_requested"]
    assert "Why does that happen?" in app.session_state["question_input"]


@pytest.mark.parametrize("subject,question,idea,result", CASES)
def test_main_visual_dispatch_uses_fallback(subject, question, idea, result):
    from streamlit.testing.v1 import AppTest
    answer = dict(status="ok", concept=idea, steps=["A supporting step."], final_answer=result)
    assert build_visual(question).spec is None
    source = ("from visual_learning.streamlit_ui import show_visual_explanation\n"
              + "show_visual_explanation(" + repr(question) + ", " + repr(answer) + ")")
    app = AppTest.from_string(source).run(timeout=30)
    assert not app.exception
    assert len(app.image) == 1
    assert any("Explanation reading sequence" in c.value for c in app.caption)
    assert app.get("download_button")


def test_spoken_answer_uses_displayed_language(monkeypatch):
    import universal_voice_ui as ui
    from answer_speech import SpeechResult
    from streamlit.testing.v1 import AppTest
    calls = []
    def synth(text, language):
        calls.append((text, language))
        return SpeechResult(b"audio fixture", language)
    monkeypatch.setattr(ui, "synthesize", synth)
    app = AppTest.from_string("""
from universal_voice_ui import show_spoken_answer
show_spoken_answer(dict(status='ok', concept='Idea', steps=[], final_answer='Result'),
                   'hi', localized_text='प्रदर्शित उत्तर')
""").run()
    next(b for b in app.button if b.label == "Prepare audio").click().run()
    assert not app.exception
    assert calls == [("प्रदर्शित उत्तर", "hi")]
    assert app.get("audio")
