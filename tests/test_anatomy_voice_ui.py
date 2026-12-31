"""Real typed-command UI tests and simulated audio callbacks; no real microphone claims."""
from ui_assertions import assert_visual_downloads
from copy import deepcopy
from io import BytesIO
from unittest.mock import MagicMock,Mock
import pytest
from visual_learning import build_visual
from visual_learning import anatomy_voice_ui as ui
from visual_learning.anatomy_speech import Recognition,MAX_AUDIO_BYTES


class Rerun(BaseException):pass


def display_for(command='',clicked='',recording=None):
    display=MagicMock()
    display.session_state={'selection':['Left ventricle'],'question_input':'Original question',
        'workflow_result':{'answer':{'final_answer':'Original answer'}}}
    display.get_option.return_value='127.0.0.1'
    display.text_input.return_value=command
    display.button.side_effect=lambda label,**kwargs:label==clicked
    display.audio_input.return_value=recording
    display.rerun.side_effect=Rerun()
    return display


@pytest.mark.parametrize('recognition,expected',[
 (Recognition('ok','highlight the mitral valve',.95),['Left ventricle','Mitral valve']),
 (Recognition('low_confidence','highlight the mitral valve',.2,'Too uncertain'),['Left ventricle']),
 (Recognition('ok','highlight the cochlea',.95),['Left ventricle']),
 (Recognition('no_speech',message='No speech'),['Left ventricle']),
 (Recognition('error',message='Recognition failed'),['Left ventricle'])])
def test_audio_callback_updates_only_valid_highlights(monkeypatch,recognition,expected):
    spec=build_visual('Draw the human heart.').spec
    recording=BytesIO(b'fixture audio');recording.size=len(recording.getvalue())
    display=display_for(recording=recording)
    original=deepcopy(display.session_state['workflow_result'])
    monkeypatch.setattr(ui,'readiness',lambda:(True,'Configured fixture'))
    adapter=Mock();adapter.transcribe.return_value=recognition
    monkeypatch.setattr(ui,'LocalSpeechRecognizer',lambda:adapter)
    with pytest.raises(Rerun):ui.controls(spec,'selection',display)
    assert display.session_state['selection']==expected
    assert display.session_state['workflow_result']==original
    assert display.session_state['question_input']=='Original question'
    saved=display.session_state['anatomy_command_state']
    assert saved['epoch']==1 and saved['transcript']==recognition.transcript
    assert not any(isinstance(value,(bytes,BytesIO)) for value in saved.values())
    display.button.side_effect=lambda *args,**kwargs:False
    display.audio_input.return_value=None
    ui.controls(spec,'selection',display)
    adapter.transcribe.assert_called_once()


def test_unavailable_and_nonlocal_microphone_do_not_transcribe(monkeypatch):
    display=display_for('Highlight the mitral valve','Apply anatomy command')
    display.get_option.return_value='0.0.0.0'
    monkeypatch.setattr(ui,'readiness',lambda:(True,'Configured fixture'))
    adapter=Mock();monkeypatch.setattr(ui,'LocalSpeechRecognizer',adapter)
    ui.controls(build_visual('Draw the human heart.').spec,'selection',display)
    assert display.session_state['selection']==['Left ventricle','Mitral valve']
    assert display.audio_input.call_args.kwargs['disabled']
    adapter.assert_not_called()


def test_oversized_recording_and_discard(monkeypatch):
    recording=BytesIO(b'x');recording.size=MAX_AUDIO_BYTES+1
    display=display_for(recording=recording)
    monkeypatch.setattr(ui,'readiness',lambda:(True,'Configured fixture'))
    adapter=Mock();monkeypatch.setattr(ui,'LocalSpeechRecognizer',adapter)
    spec=build_visual('Draw the human heart.').spec
    with pytest.raises(Rerun):ui.controls(spec,'selection',display)
    assert display.session_state['selection']==['Left ventricle']
    adapter.assert_not_called()
    saved=display.session_state['anatomy_command_state'];saved['transcript']='private voice text'
    display.button.side_effect=lambda label,**kwargs:label=='Discard recording and transcript'
    with pytest.raises(Rerun):ui.controls(spec,'selection',display)
    assert 'transcript' not in display.session_state['anatomy_command_state']


def test_actual_student_typed_commands_preserve_answer_zoom_and_downloads(monkeypatch):
    from pathlib import Path
    from streamlit.testing.v1 import AppTest
    import streamlit as st
    import classification,answer_generator
    from visual_learning import visual_interaction_ui as shared_ui
    from visual_learning.visual_elements import build_context
    st.cache_resource.clear()
    engine=Mock();engine.classify.return_value=dict(subject='Biology',chapter='Body Fluids and Circulation',difficulty='Easy',
        confidence=.9,chapter_method='test',difficulty_method='test',warnings=[],timings={})
    monkeypatch.setattr(classification,'load_models',lambda *_:object())
    monkeypatch.setattr(classification,'Classifier',lambda *_:engine)
    import universal_tutor
    client=Mock(return_value=dict(status='ok',concept='The heart pumps blood.',
        steps=['Blood passes through chambers.'],final_answer='The heart circulates blood.',
        uncertainty='',markdown='The heart pumps blood.'))
    monkeypatch.setattr(universal_tutor,'generate_tutor_answer',client)
    monkeypatch.setattr(ui,'readiness',lambda:(False,'Voice transcription unavailable: test has no local model.'))
    monkeypatch.setattr(shared_ui,'readiness',lambda:(False,'Voice transcription unavailable: test has no local model.'))
    import universal_voice_ui
    monkeypatch.setattr(universal_voice_ui,'readiness',lambda:(False,'Voice transcription unavailable in test.'))
    app=AppTest.from_file(str(Path(__file__).resolve().parents[1]/'01_educational_models/src/unified_classifier_app.py')).run(timeout=30)
    question='Draw the human heart.'
    app.text_area(key='question_input').input(question).run()
    app.button(key='submit_question').click().run(timeout=30)
    assert not app.exception and app.get('audio_input')
    assert next(a for a in app.get('audio_input') if a.proto.label=='Record a visual command').proto.disabled
    selection=next(v for v in app.multiselect if v.label=='Highlights')
    selection_key=selection.key
    context=build_context(build_visual(question).spec)
    identifiers={e.name:e.id for e in context.elements}
    original=deepcopy(app.session_state['workflow_result'])
    zoom_key=next(v for v in app.slider if v.label=='Diagram zoom (%)').key
    app.slider(key=zoom_key).set_value(175).run(timeout=30)
    def command(text,expected):
        next(v for v in app.text_input if v.label=='Typed visual command').input(text).run()
        next(v for v in app.button if v.label=='Apply visual command').click().run(timeout=30)
        assert not app.exception
        assert app.multiselect(key=selection_key).value==[identifiers[name] for name in expected]
        assert app.slider(key=zoom_key).value==175
        assert app.text_area(key='question_input').value==question
        assert app.session_state['workflow_result']==original
        assert assert_visual_downloads(app)
    command('Highlight the bicuspid valve.',['Mitral valve'])
    assert 'Mitral valve: Between the left atrium and left ventricle.' in '\n'.join(v.value for v in app.markdown)
    command('Show the aorta.',['Mitral valve','Aorta'])
    command('Remove the aorta highlight.',['Mitral valve'])
    command('Highlight the cochlea.',['Mitral valve'])
    assert any('No exact supported element' in v.value for v in app.warning)
    command('Highlight the valve.',['Mitral valve'])
    assert any('Ambiguous element' in v.value for v in app.warning)
    next(v for v in app.button if v.label=='Clear highlights').click().run(timeout=30)
    assert app.multiselect(key=selection_key).value==[]
    app.multiselect(key=selection_key).set_value([identifiers['Left ventricle']]).run(timeout=30)
    assert app.multiselect(key=selection_key).value==[identifiers['Left ventricle']]
    assert app.slider(key=zoom_key).value==175 and app.session_state['workflow_result']==original
    engine.classify.assert_not_called()
    client.assert_called_once()


def test_legacy_anatomy_auto_recording_does_not_replay(monkeypatch):
    recording=BytesIO(b'fixture');recording.size=7
    display=display_for(recording=recording)
    monkeypatch.setattr(ui,'readiness',lambda:(True,'Fixture backend'))
    adapter=Mock();adapter.transcribe.return_value=Recognition('ok','clear highlights',.99)
    monkeypatch.setattr(ui,'LocalSpeechRecognizer',lambda:adapter)
    spec=build_visual('Draw the human heart.').spec
    with pytest.raises(Rerun):ui.controls(spec,'selection',display)
    ui.controls(spec,'selection',display)
    adapter.transcribe.assert_called_once()
    assert display.session_state['selection']==[]
    assert all(c.args[0]!='Transcribe and apply' for c in display.button.call_args_list)
