"""Presentation behavior is software evidence, not educational accuracy."""
from pathlib import Path
from copy import deepcopy
from unittest.mock import Mock
import json,xml.etree.ElementTree as ET
import pytest
import streamlit as st
from streamlit.testing.v1 import AppTest
from answer_quality import parse_answer
from ui_design.components import remember,prefill,regenerate,explanation_copy
from ui_design.theme import THEMES,contrast

APP=Path(__file__).parents[1]/'01_educational_models/src/unified_classifier_app.py'

@pytest.mark.parametrize('theme',THEMES)
def test_readable_theme_token_contrast_and_focus(theme):
 c=THEMES[theme]
 for bg in ('bg','surface','sidebar','lavender'):
  for text in ('text','muted'):
   assert contrast(c[text],c[bg])>=4.5,(theme,text,bg)
 assert contrast(c['on_accent'],c['accent'])>=4.5
 assert contrast(c['teal'],c['surface'])>=3

def test_brand_asset_and_styles_are_local_and_non_executable():
 import ui_design
 root=Path(ui_design.__file__).parent
 svg=ET.parse(root/'brand_mark.svg').getroot()
 assert all(e.tag.split('}')[-1] in ('svg','rect','path') for e in svg.iter())
 assert not any(k.lower().startswith(('on','href')) for e in svg.iter() for k in e.attrib)
 css=(root/'styles.css').read_text('utf-8')
 assert '@import' not in css and 'https://' not in css
 assert 'prefers-reduced-motion:reduce' in css and ':focus-visible' in css

def test_recent_prompt_state_has_no_model_side_effect_or_persistence():
 state={'workflow_result':{'answer':'old'},'question_input':'old'}
 for i in range(12):remember(state,f'Question {i}')
 remember(state,'Question 11')
 assert len(state['bm_recent_prompts'])==8 and state['bm_recent_prompts'][0]=='Question 11'
 prior=state['bm_recent_prompts'][:]
 remember(state,'x'*4001)
 assert state['bm_recent_prompts']==prior
 prefill(state,'नया प्रश्न')
 assert state['question_input']=='नया प्रश्न' and 'workflow_result' not in state
 regenerate(state)
 assert state['question_input']=='नया प्रश्न' and state['bm_regenerate_requested']

def test_explanation_export_keeps_sql_status_and_uncertainty():
 query='SELECT department, AVG(salary) FROM employees GROUP BY department HAVING COUNT(*) > 3;'
 answer=parse_answer(json.dumps(dict(concept='Aggregation',steps=['Group departments.'],final_answer=query,uncertainty='Execution was not checked.',status='uncertain')))
 text=explanation_copy(answer)
 assert query in text and '**Answer status:** uncertain' in text
 assert 'Execution was not checked.' in text and 'not the complete explanation' in text

@pytest.fixture
def configured_app(monkeypatch):
 import classification,answer_generator
 st.cache_resource.clear()
 answer=parse_answer(json.dumps(dict(concept='Work',steps=['Use W=F*d.','Substitute 6 N and 4 m.','Calculate 24 J.'],final_answer='24 J',uncertainty='Only the explicit calculation was checked.',status='ok')))
 engine=Mock();engine.classify.return_value=dict(subject='Physics',chapter='Work Power & Energy',difficulty='Easy',confidence=.9,chapter_method='trained',difficulty_method='trained',warnings=[],timings={})
 generate=Mock(return_value=answer);loader=Mock(return_value=object())
 monkeypatch.setattr(classification,'load_models',loader)
 monkeypatch.setattr(classification,'Classifier',lambda *_:engine)
 monkeypatch.setattr(answer_generator,'generate_answer_result',generate)
 yield generate,loader
 st.cache_resource.clear()

def test_subject_cards_prefill_without_forcing_a_class_or_inference(configured_app):
 generate,loader=configured_app
 app=AppTest.from_file(str(APP)).run(timeout=40)
 assert not app.exception
 assert any("**India's Multilingual Voice AI-Powered Intelligent Tutoring Platform for K-12 Students**" in m.value for m in app.markdown)
 app.button(key='bm_subject_Physics').click().run()
 assert app.session_state['bm_subject']=='Physics'
 next(b for b in app.button if b.key and b.key.startswith('bm_suggest_home_Physics')).click().run()
 assert 'convex lens' in app.text_area(key='question_input').value
 assert not any(r.key=='bm_nav' for r in app.radio)
 assert all(any(b.key=='bm_subject_'+name.replace(' ','_') for b in app.button) for name in ('Mathematics','Physics','Chemistry','Biology','Computer Science'))
 assert not app.metric and not app.exception
 generate.assert_not_called();loader.assert_not_called()

def test_reading_themes_history_and_regenerate_preserve_boundaries(configured_app):
 generate,loader=configured_app
 app=AppTest.from_file(str(APP)).run(timeout=40)
 app.text_area(key='question_input').input('Find work done by 6 N over 4 m.').run()
 app.button(key='submit_question').click().run(timeout=40)
 assert not app.exception and generate.call_count==1
 original=deepcopy(app.session_state['workflow_result'])
 assert not any(r.key=='bm_nav' for r in app.radio)
 assert app.button(key='bm_subject_Physics')
 app.radio(key='bm_theme').set_value('Dark').run()
 assert not any(r.key=='bm_reading_mode' for r in app.radio)
 assert not any(s.label=='Step to explore' for s in app.slider)
 assert any('24 J' in m.value for m in app.markdown)
 assert app.session_state['workflow_result']==original and generate.call_count==1
 assert any('Only the explicit calculation was checked.' in w.value for w in app.warning)
 assert app.get('download_button')
 assert 'Find work done by 6 N over 4 m.' in app.session_state['bm_recent_prompts']
 app.button(key='bm_regenerate').click().run(timeout=40)
 assert not app.exception and generate.call_count==2
 assert app.text_area(key='question_input').value=='Find work done by 6 N over 4 m.'
 assert not app.session_state.get('bm_regenerate_requested',False)

@pytest.mark.parametrize('language,question',[('hi','x^2-9=0 के मूल निकालो।'),('hi-Latn','x^2-9=0 ke roots nikalo.')])
def test_redesigned_language_controls_do_not_bypass_confirmation(configured_app,language,question):
 generate,loader=configured_app
 app=AppTest.from_file(str(APP)).run(timeout=40)
 app.selectbox(key='bm_input_language').set_value(language).run()
 app.text_area(key='question_input').input(question).run()
 assert app.button(key='submit_question').disabled
 assert not app.exception
 generate.assert_not_called();loader.assert_not_called()
 assert app.selectbox(key='bm_speech_language').options==['English']


def test_service_failure_retains_classification_and_allows_explicit_retry(configured_app):
 generate,loader=configured_app
 answer=generate.return_value
 generate.side_effect=[RuntimeError('Synthetic local model outage'),answer]
 app=AppTest.from_file(str(APP)).run(timeout=40)
 app.text_area(key='question_input').input('Find work done by 6 N over 4 m.').run()
 app.button(key='submit_question').click().run(timeout=40)
 assert not app.exception and app.error
 developer=next(e for e in app.expander if e.label=='Developer details')
 assert not developer.proto.expanded
 assert {m.label:m.value for m in developer.metric}['Subject']=='Physics'
 assert not app.button(key='submit_question').disabled
 app.button(key='submit_question').click().run(timeout=40)
 assert not app.exception and not app.error and generate.call_count==2
 assert any('24 J' in m.value for m in app.markdown)
 assert loader.call_count==1


def test_native_pdf_picker_matches_existing_ten_mib_project_limit(configured_app):
 generate,loader=configured_app
 app=AppTest.from_file(str(APP)).run(timeout=40)
 assert not app.exception
 uploader=app.get('file_uploader')[0]
 assert uploader.proto.max_upload_size_mb==10
 assert app.button(key='load_pdfs').disabled
 generate.assert_not_called();loader.assert_not_called()
