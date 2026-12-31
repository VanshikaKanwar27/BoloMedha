"""Shared controls and real Streamlit reruns; simulated ASR is labelled as such."""
from copy import deepcopy
from io import BytesIO
from unittest.mock import MagicMock,Mock
import pytest
from visual_learning import visual_interaction_ui as ui
from visual_learning.anatomy_speech import Recognition,MAX_AUDIO_BYTES
from visual_learning.visual_elements import build_context
from test_universal_visual_commands import spec

class Rerun(BaseException):pass


def display(command='',clicked='',recording=None):
    surface=MagicMock()
    surface.session_state={'question_input':'Original question','workflow_result':{'answer':{'final_answer':'Original answer'}}}
    surface.get_option.return_value='127.0.0.1'
    surface.selectbox.side_effect=lambda label,options,key,**kw:surface.session_state.get(key,options[0])
    surface.multiselect.side_effect=lambda label,options,key,**kw:surface.session_state.get(key,[])
    surface.text_input.return_value=command
    surface.button.side_effect=lambda label,**kw:label==clicked
    surface.audio_input.return_value=recording
    surface.rerun.side_effect=Rerun()
    return surface


@pytest.mark.parametrize('recognition,selected',[
    (Recognition('ok','highlight resistor r1',.95),('main:resistor_0',)),
    (Recognition('ok','highlight the aorta',.95),()),
    (Recognition('low_confidence','highlight resistor r1',.4,'Low confidence'),()),
    (Recognition('unknown_speech','[unk] highlight r1',.99,'Unknown speech'),()),
    (Recognition('no_speech',message='No speech'),()),
    (Recognition('error',message='Recognition failed'),()),
])
def test_speech_callback_changes_only_valid_selection(monkeypatch,recognition,selected):
    context=build_context(spec('circuit'));recording=BytesIO(b'fixture');recording.size=7
    surface=display(recording=recording)
    original=deepcopy(surface.session_state['workflow_result'])
    monkeypatch.setattr(ui,'readiness',lambda:(True,'Fixture backend'))
    monkeypatch.setattr(ui,'vocabulary_report',lambda *_:dict(missing_words=[],unknown_token_supported=True))
    adapter=Mock();adapter.transcribe.return_value=recognition
    monkeypatch.setattr(ui,'VisualSpeechRecognizer',lambda:adapter)
    with pytest.raises(Rerun):ui.controls(context,'question',surface)
    saved=surface.session_state['visual_interaction_state'];scope=context.key+':main'
    assert tuple(saved['selections'][scope])==selected
    assert surface.session_state['workflow_result']==original
    assert surface.session_state['question_input']=='Original question'
    assert not any(isinstance(value,(bytes,BytesIO)) for value in saved.values())
    phrases=adapter.transcribe.call_args.kwargs['phrases']
    assert '[unk]' in phrases and 'highlight the aorta' not in phrases
    surface.button.side_effect=lambda *a,**kw:False;surface.audio_input.return_value=None
    ui.controls(context,'question',surface)
    adapter.transcribe.assert_called_once()


def test_active_visual_switch_discards_audio_and_does_not_copy_targets(monkeypatch):
    context=build_context(spec('molecule',molecules=['ethanol','benzene']))
    surface=display('Show the oxygen atom','Apply visual command')
    monkeypatch.setattr(ui,'readiness',lambda:(False,'Unavailable fixture'))
    first=ui.controls(context,'molecules',surface)
    assert first['selected'] and first['active']=='molecule_0'
    epoch=surface.session_state['visual_interaction_state']['epoch']
    surface.session_state['visual_active_molecules']='molecule_1'
    surface.button.side_effect=lambda *a,**kw:False
    second=ui.controls(context,'molecules',surface)
    saved=surface.session_state['visual_interaction_state']
    assert saved['epoch']>epoch
    assert saved['selections'][context.key+':molecule_1']==[]
    assert first['selected']==second['selected']  # First panel retains its own highlight.


def test_question_frame_and_subject_switches_isolate_state(monkeypatch):
    monkeypatch.setattr(ui,'readiness',lambda:(False,'Unavailable fixture'))
    surface=display('Show smallest element','Apply visual command')
    c0=build_context(spec('sorting'),0);first=ui.controls(c0,'sorting_question',surface)
    assert first['selected']
    surface.button.side_effect=lambda *a,**kw:False
    assert not ui.controls(build_context(spec('sorting'),1),'sorting_question',surface)['selected']
    assert not ui.controls(build_context(spec('circuit')),'new_question',surface)['selected']


def test_audio_limits_and_remote_server_fail_closed(monkeypatch):
    monkeypatch.setattr(ui,'readiness',lambda:(True,'Configured fixture'))
    monkeypatch.setattr(ui,'vocabulary_report',lambda *_:dict(missing_words=[],unknown_token_supported=True))
    adapter=Mock();monkeypatch.setattr(ui,'VisualSpeechRecognizer',adapter)
    recording=BytesIO(b'x');recording.size=MAX_AUDIO_BYTES+1
    surface=display(recording=recording)
    with pytest.raises(Rerun):ui.controls(build_context(spec('circuit')),'question',surface)
    adapter.assert_not_called()
    surface=display(recording=recording);surface.get_option.return_value='0.0.0.0'
    ui.controls(build_context(spec('circuit')),'question',surface)
    assert surface.audio_input.call_args.kwargs['disabled']


def test_displaying_a_visual_does_not_load_native_speech(monkeypatch):
    monkeypatch.setattr(ui,'readiness',lambda:(True,'Configured fixture'))
    inspect=Mock(side_effect=AssertionError('Native weights must stay lazy'))
    monkeypatch.setattr(ui,'vocabulary_report',inspect)
    adapter=Mock(side_effect=AssertionError('No recording submitted'))
    monkeypatch.setattr(ui,'VisualSpeechRecognizer',adapter)
    surface=display()
    ui.controls(build_context(spec('circuit')),'lazy',surface)
    inspect.assert_not_called();adapter.assert_not_called()


@pytest.mark.parametrize('kind,command',[
    ('function','Highlight the vertex'),('circuit','Show the battery'),
    ('molecule','Show the oxygen atom'),('anatomy','Highlight the mitral valve'),
    ('sorting','Show the smallest element'),
])
def test_five_subject_streamlit_controls_and_zoom_preserve_answer(tmp_path,monkeypatch,kind,command):
    from streamlit.testing.v1 import AppTest
    from visual_learning import streamlit_ui
    from visual_learning.engine import VisualResult
    monkeypatch.setattr(ui,'readiness',lambda:(False,'Unavailable in automated test'))
    s=spec(kind)
    monkeypatch.setattr(streamlit_ui,'_build',lambda *args:VisualResult('ready',True,s))
    script=tmp_path/'visual_app.py'
    script.write_text("import streamlit as st\nfrom visual_learning.streamlit_ui import show_visual_explanation\n"+
        'from visual_learning.specs import VisualSpec\nfrom visual_learning.engine import VisualResult\n'+
        'import visual_learning.streamlit_ui as visual_ui\n'+
        'st.session_state.setdefault("workflow_result",{"answer":{"final_answer":"unchanged"}})\n'+
        'show_visual_explanation("Fixture visual",{"status":"ok"})\n',encoding='utf-8')
    app=AppTest.from_file(str(script)).run(timeout=30)
    assert not app.exception
    assert any(e.label=='Voice and typed visual commands' for e in app.expander)
    original=deepcopy(app.session_state['workflow_result'])
    zoom=next(v for v in app.slider if v.label=='Diagram zoom (%)');zoom.set_value(175).run(timeout=30)
    next(v for v in app.text_input if v.label=='Typed visual command').input(command).run(timeout=30)
    next(v for v in app.button if v.label=='Apply visual command').click().run(timeout=30)
    assert not app.exception and not any('rendering or validation failed' in i.value for i in app.info)
    assert app.session_state['workflow_result']==original
    assert next(v for v in app.multiselect if v.label=='Highlights').value
    assert next(v for v in app.slider if v.label=='Diagram zoom (%)').value==175
    assert len(app.get('download_button'))==2


def test_automatic_recording_is_not_replayed_and_new_upload_can_clear(monkeypatch):
    context=build_context(spec('circuit'))
    recording=BytesIO(b'fixture');recording.size=7;recording.file_id='upload-one'
    surface=display(recording=recording)
    monkeypatch.setattr(ui,'readiness',lambda:(True,'Fixture backend'))
    monkeypatch.setattr(ui,'vocabulary_report',lambda *_:dict(missing_words=[],unknown_token_supported=True))
    adapter=Mock();adapter.transcribe.side_effect=[Recognition('ok','highlight resistor r1',.95),Recognition('ok','clear highlights',.99)]
    monkeypatch.setattr(ui,'VisualSpeechRecognizer',lambda:adapter)
    original=deepcopy(surface.session_state['workflow_result'])
    with pytest.raises(Rerun):ui.controls(context,'automatic',surface)
    first=ui.controls(context,'automatic',surface)  # Same upload retained on rerun.
    assert first['selected']==('main:resistor_0',)
    adapter.transcribe.assert_called_once()
    assert all(c.args[0]!='Transcribe and apply' for c in surface.button.call_args_list)
    recording.file_id='upload-two'  # A new recording is not a replay.
    with pytest.raises(Rerun):ui.controls(context,'automatic',surface)
    assert not ui.controls(context,'automatic',surface)['selected']
    assert adapter.transcribe.call_count==2
    assert surface.session_state['workflow_result']==original


def test_recording_reader_bounds_untrusted_size_and_failure_replay():
    from visual_learning.recorded_commands import take_recording
    saved={}
    recording=BytesIO(b'x'*(MAX_AUDIO_BYTES+100));recording.size=1
    result=take_recording(recording,saved)
    assert result['raw'] is None and '512 KiB' in result['error']
    assert recording.tell()==MAX_AUDIO_BYTES+1
    assert take_recording(recording,saved) is None
    broken=Mock();broken.file_id='broken';broken.size=10;broken.seek.side_effect=OSError('unavailable')
    assert 'could not be read' in take_recording(broken,saved)['error']
    assert take_recording(broken,saved) is None
