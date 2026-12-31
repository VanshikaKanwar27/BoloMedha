from pathlib import Path
from unittest.mock import Mock

import pytest
import streamlit as st
from streamlit.testing.v1 import AppTest

import answer_generator
import classification
from answer_quality import parse_answer

APP = Path(__file__).resolve().parents[1] / '01_educational_models/src/unified_classifier_app.py'

@pytest.fixture(autouse=True)
def isolated_classifier_resource_cache():
    # Mock classifiers from other AppTests must not survive into this module.
    st.cache_resource.clear()
    yield
    st.cache_resource.clear()



def test_one_button_displays_and_invalidates_results(monkeypatch):
    import json
    answer = parse_answer(json.dumps({'concept': 'Work', 'steps': ['Use W = F*d.'], 'final_answer': '24 J', 'uncertainty': '', 'status': 'ok'}))
    engine = Mock()
    engine.classify.return_value = {'subject': 'Physics', 'chapter': 'Work Power & Energy', 'difficulty': 'Easy',
                                    'confidence': .9, 'chapter_method': 'trained', 'difficulty_method': 'trained', 'warnings': [], 'timings': {}}
    generate = Mock(return_value=answer)
    loader = Mock(return_value=object())
    monkeypatch.setattr(classification, 'load_models', loader)
    monkeypatch.setattr(classification, 'Classifier', lambda *_: engine)
    monkeypatch.setattr(answer_generator, 'generate_answer_result', generate)
    app = AppTest.from_file(str(APP)).run(timeout=30)
    assert app.button(key='submit_question') and app.button(key='reset_question') and not app.exception
    app.text_area[0].input('Find work done by 6 N over 4 m.').run()
    app.button(key='submit_question').click().run(timeout=30)
    assert not app.exception
    developer = next(e for e in app.expander if e.label == 'Developer details')
    assert not developer.proto.expanded
    assert {m.label: m.value for m in developer.metric}['Subject'] == 'Physics'
    assert any('24 J' in element.value for element in app.markdown)
    app.run()
    assert generate.call_count == 1
    app.text_area[0].input('A different question').run()
    assert len(app.metric) == 0
    assert not any('24 J' in element.value for element in app.markdown)
    app.button(key='submit_question').click().run(timeout=30)
    assert not app.exception and generate.call_count == 2
    assert loader.call_count == 1
    app.button(key='reset_question').click().run()
    assert app.text_area[0].value == ''
    assert not app.metric and not app.exception
    assert not any('24 J' in element.value for element in app.markdown)


def test_empty_input_does_not_load_models(monkeypatch):
    loader = Mock(side_effect=AssertionError('Must not load'))
    monkeypatch.setattr(classification, 'load_models', loader)
    app = AppTest.from_file(str(APP)).run(timeout=30)
    app.button(key='submit_question').click().run()
    assert not app.exception and any('enter a question' in warning.value for warning in app.warning)
    loader.assert_not_called()
