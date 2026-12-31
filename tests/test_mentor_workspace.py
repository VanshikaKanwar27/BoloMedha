"""Focused presentation/language regressions; mocked translations are not accuracy evidence."""
from copy import deepcopy
from pathlib import Path
from unittest.mock import Mock
import pytest
from streamlit.testing.v1 import AppTest

QUESTION='Draw a convex lens ray diagram with the object beyond 2F.'


def lens_answer():
    from answer_generator import generate_answer_result
    client=Mock();client.generate.side_effect=AssertionError('The supported diagram is deterministic')
    return generate_answer_result(QUESTION,'Physics',client=client,prefer_local=True)


def test_concise_optics_keeps_original_equations_and_illustrative_disclosure():
    from ui_design.answer_view import learning_view
    a=lens_answer();original=deepcopy(a);short=learning_view(a)
    assert a==original and short['steps']==[]
    for term in ('between F and 2F','real','inverted','diminished','illustrative'):assert term in short['final_answer']
    assert 'd_i=' not in short['final_answer'] and '1/f' in str(original['steps'])
    assert short['uncertainty']==original['uncertainty']


def test_automatic_hindi_answer_is_primary_and_visual_commands_do_not_retranslate(monkeypatch):
    import streamlit as st,classification,answer_generator
    from multilingual import streamlit_ui as languages
    st.cache_resource.clear()
    engine=Mock();engine.classify.return_value=dict(subject='Physics',chapter='Ray Optics',difficulty='Easy',confidence=.9,chapter_method='test',difficulty_method='test',warnings=[],timings={})
    monkeypatch.setattr(classification,'load_models',lambda *_:object())
    monkeypatch.setattr(classification,'Classifier',lambda *_:engine)
    generate=Mock(return_value=lens_answer());monkeypatch.setattr(answer_generator,'generate_answer_result',generate)
    translate=Mock(return_value=dict(text='उत्तल लेंस से प्रतिबिंब F और 2F के बीच बनता है। यह वास्तविक, उल्टा और छोटा है।',seconds=.01,verified=False))
    monkeypatch.setattr(languages,'translate_text',translate)
    app=AppTest.from_file(str(Path(answer_generator.__file__).with_name('unified_classifier_app.py'))).run(timeout=40)
    assert not any(r.key=='bm_nav' for r in app.radio)
    assert not any('Your learning space' in str(r.label) for r in app.radio)
    app.selectbox(key='bm_explanation_language').set_value('hi').run()
    app.text_area(key='question_input').input(QUESTION).run()
    app.button(key='submit_question').click().run(timeout=40)
    assert not app.exception and any('वास्तविक' in m.value for m in app.markdown)
    assert any('उल्टा' in m.value and 'छोटा' in m.value for m in app.markdown)
    assert not any(r.key in ('bm_nav','bm_reading_mode') for r in app.radio)
    developer=next(e for e in app.expander if e.label=='Developer details')
    assert not developer.proto.expanded
    assert {m.label:m.value for m in developer.metric}['Subject']=='Physics'
    assert any(e.label=='Original English solution and calculations' and not e.proto.expanded for e in app.expander)
    assert any(e.label=='Voice and typed visual commands' and e.proto.expanded for e in app.expander)
    assert app.image and len(app.get('download_button'))>=3
    original=deepcopy(app.session_state['workflow_result'])
    next(t for t in app.text_input if t.label=='Typed visual command').input('Highlight the lens').run()
    next(b for b in app.button if b.label=='Apply visual command').click().run(timeout=40)
    assert not app.exception and app.session_state['workflow_result']==original
    translate.assert_not_called();generate.assert_called_once();engine.classify.assert_called_once()
    assert not any(b.label=='Transcribe and apply' for b in app.button)
    assert not any(b.label=='Generate preferred-language explanation' for b in app.button)
    st.cache_resource.clear()


@pytest.mark.parametrize('failure',[ValueError('Technical content was removed'),RuntimeError('private internal detail')])
def test_translation_failure_is_visible_cached_and_only_explicitly_retried(tmp_path,monkeypatch,failure):
    from multilingual import streamlit_ui as languages
    translate=Mock(side_effect=failure);monkeypatch.setattr(languages,'translate_text',translate)
    script=tmp_path/'translation_failure.py'
    script.write_text("import streamlit as st\nfrom multilingual.streamlit_ui import localized_explanation\nfrom multilingual.config import LanguagePreferences\na=dict(concept='Light',steps=[],final_answer='Real image',uncertainty='',status='ok')\nlocalized_explanation(st,a,LanguagePreferences(explanation_language='hi'))\n",encoding='utf-8')
    app=AppTest.from_file(str(script)).run(timeout=30)
    assert not app.exception and app.warning
    assert 'original English answer is retained' in app.warning[0].value
    assert 'private internal detail' not in app.warning[0].value
    app.run();translate.assert_called_once()
    app.button[0].click().run();assert translate.call_count==2


@pytest.mark.parametrize('where',['beyond 2F','at 2F','between F and 2F','at F','between F and the lens','at infinity'])
def test_curated_hindi_optical_terms_keep_technical_signature(where):
    from answer_generator import generate_answer_result
    from answer_quality import answer_markdown
    from ui_design.answer_view import learning_view,optical_hindi,explanation_source
    from multilingual.text import signature
    a=generate_answer_result('Draw a convex lens with the object '+where+'.','Physics',client=Mock(),prefer_local=True)
    source=explanation_source(a);localized=optical_hindi(a,source)
    assert 'Step-by-step solution' not in source
    assert localized is not None
    assert signature(source)==signature(localized['text'])
    assert 'प्रतिबन्ध' not in localized['text'] and 'विपरीत' not in localized['text']
    if where=='beyond 2F':
        assert 'लेंस की दूसरी ओर' in localized['text'] and 'उल्टा' in localized['text'] and 'छोटा' in localized['text']
    assert not optical_hindi(dict(a,status='uncertain'),source)
    assert not optical_hindi(a,source+' 999')


@pytest.mark.parametrize('draft,valid',[
    ('Draw a convex lens with the object beyond 2F.',True),
    ('Object is to the right of 2F. Draw the ray diagram of a concave lens.',False),
    ('Draw a convex lens with the object to the right of 2F.',False),
    ('Draw a concave lens with the object beyond 2F.',False),
])
def test_optical_translation_concepts_preserve_lens_and_position(draft,valid):
    from multilingual.terminology import concepts_preserved
    assert concepts_preserved('वस्तु 2F से परे है। उत्तल लेंस का किरण आरेख बनाइए।',draft) is valid


def test_rejected_hindi_interpretation_can_be_manually_reviewed_without_bypass(tmp_path,monkeypatch):
    from multilingual import streamlit_ui as ui
    monkeypatch.setattr(ui,'translate_text',lambda *_:dict(text='Object is to the right of 2F. Draw a concave lens.',verified=False))
    script=tmp_path/'optical_confirmation.py'
    script.write_text("import streamlit as st\nfrom multilingual.streamlit_ui import canonical_question\nfrom multilingual.config import LanguagePreferences\nq,ready=canonical_question(st,'वस्तु 2F से परे है। उत्तल लेंस का किरण आरेख बनाइए।',LanguagePreferences(input_language='hi'))\nst.write('READY='+str(ready))\n",encoding='utf-8')
    app=AppTest.from_file(str(script)).run(timeout=30)
    app.button[0].click().run()
    assert not app.exception and app.warning and not app.checkbox
    app.text_area[0].input('Draw a convex lens with the object beyond 2F.').run()
    assert not app.checkbox[0].disabled and not app.checkbox[0].value
    app.checkbox[0].check().run()
    assert any('READY=True' in m.value for m in app.markdown)
    app.text_area[0].input('Draw a concave lens with the object beyond 2F.').run()
    assert app.checkbox[0].disabled and any('READY=False' in m.value for m in app.markdown)


def test_confirmed_manual_hindi_solution_survives_highlight_and_clear(monkeypatch):
    import streamlit as st,classification,answer_generator
    from multilingual import streamlit_ui as languages
    st.cache_resource.clear()
    engine=Mock();engine.classify.return_value=dict(subject='Physics',chapter='Ray Optics',difficulty='Easy',confidence=.9,chapter_method='test',difficulty_method='test',warnings=[],timings={})
    monkeypatch.setattr(classification,'load_models',lambda *_:object())
    monkeypatch.setattr(classification,'Classifier',lambda *_:engine)
    generate=Mock(return_value=lens_answer());monkeypatch.setattr(answer_generator,'generate_answer_result',generate)
    translate=Mock(side_effect=ValueError('Optical identity changed'))
    monkeypatch.setattr(languages,'translate_text',translate)
    app=AppTest.from_file(str(Path(answer_generator.__file__).with_name('unified_classifier_app.py'))).run(timeout=40)
    app.selectbox(key='bm_explanation_language').set_value('hi').run()
    app.text_area(key='question_input').input('वस्तु 2F से परे है। उत्तल लेंस का किरण आरेख बनाइए।').run()
    next(b for b in app.button if b.label=='Prepare English interpretation').click().run()
    next(t for t in app.text_area if t.label=='Review the English interpretation').input(QUESTION).run()
    next(c for c in app.checkbox if c.label.startswith('I confirm')).check().run()
    app.button(key='submit_question').click().run(timeout=40)
    assert not app.exception
    original=deepcopy(app.session_state['workflow_result'])
    for command in ('Highlight the lens','Clear highlights'):
        next(t for t in app.text_input if t.label=='Typed visual command').input(command).run()
        next(b for b in app.button if b.label=='Apply visual command').click().run(timeout=40)
        assert not app.exception and app.session_state['workflow_result']==original
        assert next(c for c in app.checkbox if c.label.startswith('I confirm')).value
        assert any('उल्टा' in m.value for m in app.markdown)
    translate.assert_called_once();generate.assert_called_once();engine.classify.assert_called_once()
    st.cache_resource.clear()
