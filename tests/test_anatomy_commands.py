"""Deterministic commands and synthetic WAV checks; not microphone recognition evidence."""
from array import array
from dataclasses import replace
from io import BytesIO
import json
import math
import sys
from types import SimpleNamespace
from unittest.mock import Mock
import wave
import pytest
from visual_learning import build_visual
from visual_learning.anatomy_commands import parse_command, structures
from visual_learning import anatomy_speech as speech
from visual_learning.specs import VisualSpec


@pytest.fixture
def heart():return build_visual('Draw the human heart.').spec


@pytest.mark.parametrize('command,expected',[
 ('Highlight the mitral valve.',['Mitral valve']),('Show the aorta.',['Aorta']),
 ('Circle the left ventricle.',['Left ventricle']),('Highlight the pulmonary artery.',['Pulmonary artery']),
 ('Select the right atrium.',['Right atrium']),('Highlight the aorta and mitral valve.',['Aorta','Mitral valve']),
 ('Please highlight the bicuspid valve.',['Mitral valve']),
 ('Could you please select the aortic semilunar valve please?',['Aortic valve']),
 ('Highlight aorta, mitral valve & left ventricle',['Aorta','Mitral valve','Left ventricle']),
 ('Highlight the pulmonary arteries.',['Pulmonary artery'])])
def test_commands_resolve_current_registry_ids(heart,command,expected):
    result=parse_command(command,heart)
    assert result.valid and list(result.labels)==expected,result.message
    by_label={e['label']:e['id'] for e in structures(heart)}
    assert set(result.structure_ids)=={by_label[label] for label in expected}
    assert all(i.startswith('anatomy-heart-') for i in result.structure_ids)


def test_clear_remove_add_and_no_mutation(heart):
    original=['Aorta','Mitral valve']
    assert parse_command('Remove the aorta highlight.',heart,original).labels==('Mitral valve',)
    assert parse_command('Clear highlights.',heart,original).labels==()
    assert parse_command('Highlight the aorta.',heart,original).labels==tuple(original)
    assert original==['Aorta','Mitral valve']


@pytest.mark.parametrize('command',['Highlight the valve','Show the ventricle','Select the atrium'])
def test_ambiguity_abstains(heart,command):
    result=parse_command(command,heart,['Aorta'])
    assert not result.valid and 'Ambiguous' in result.message and result.labels==('Aorta',)


@pytest.mark.parametrize('command',[
 'Highlight the cochlea','Show the interatrial septum','Highlight the metral valve',
 'Highlight the aorta and an extra valve','Highlight the left pulmonary artery',
 'Show me everything','Highlight the aorta and','Open a browser',
 'Highlight aorta; delete files','Highlight <script>alert(1)</script>','Clear highlights and show aorta',
 '', 'x'*257])
def test_unknown_or_out_of_scope_is_atomic(heart,command):
    result=parse_command(command,heart,['Mitral valve'])
    assert not result.valid and result.labels==('Mitral valve',)


def test_limit_and_multi_diagram_ambiguity(heart):
    current=[e['label'] for e in structures(heart)][:8]
    assert not parse_command('Highlight the aorta',heart,current).valid
    combined=build_visual('Draw the human brain and nervous system.').spec
    result=parse_command('Highlight the cerebellum',combined)
    assert not result.valid and 'Ambiguous' in result.message


def test_ear_alias_and_long_label_containing_and():
    ear=build_visual('Draw the human ear.').spec
    assert parse_command('Select the eustachian tube and eardrum',ear).labels==('Auditory tube','Tympanic membrane')
    skeleton=build_visual('Draw the human skeleton.').spec
    assert parse_command('Highlight the radius and ulna and femur',skeleton).labels==('Radius and ulna','Femur')


def test_command_and_manual_spec_have_identical_exports(heart):
    from visual_learning.rendering import render_visual
    result=parse_command('Highlight bicuspid valve and aorta',heart)
    data=heart.data;data['highlights']=list(result.labels)
    commanded=VisualSpec.create('anatomy',heart.title,heart.caption,data)
    data['highlights']=['Mitral valve','Aorta']
    manual=VisualSpec.create('anatomy',heart.title,heart.caption,data)
    a,b=render_visual(commanded),render_visual(manual)
    assert a.svg==b.svg and a.png==b.png and a.facts==b.facts


def wav_data(seconds=.4,rate=16000,channels=1,width=2,silent=False):
    raw=BytesIO()
    with wave.open(raw,'wb') as out:
        out.setnchannels(channels);out.setsampwidth(width);out.setframerate(rate)
        samples=array('h',[0 if silent else int(3000*math.sin(2*math.pi*400*i/rate)) for i in range(int(seconds*rate)*channels)])
        out.writeframes(samples.tobytes() if width==2 else bytes([128])*len(samples))
    return raw.getvalue()


@pytest.mark.parametrize('raw',[b'',b'not wav',b'x'*(speech.MAX_AUDIO_BYTES+1),wav_data(rate=8000),
    wav_data(channels=2),wav_data(width=1),wav_data(seconds=.05),wav_data(seconds=15.1),wav_data()[:-10]],
    ids=['empty','not-wav','oversized','wrong-rate','stereo','wrong-width','too-short','too-long','truncated'])
def test_audio_limits_and_malformed_audio(raw):
    result=speech.LocalSpeechRecognizer().transcribe(raw)
    assert result.status=='invalid_audio' and not result.transcript


def test_silence_and_unavailable_do_not_decode(monkeypatch):
    decode=Mock();monkeypatch.setattr(speech,'_decode',decode)
    assert speech.LocalSpeechRecognizer().transcribe(wav_data(silent=True)).status=='silence'
    monkeypatch.setattr(speech,'readiness',lambda:(False,'No local model'))
    assert speech.LocalSpeechRecognizer().transcribe(wav_data()).status=='unavailable'
    decode.assert_not_called()


@pytest.mark.parametrize('text,confidence,status',[
 ('highlight the mitral valve',.95,'ok'),('highlight the mitral valve',.3,'low_confidence'),
 ('highlight the mitral valve',None,'low_confidence'),('',.9,'no_speech'),
 ('highlight the mitral valve',float('nan'),'low_confidence'),('x'*257,.9,'error')])
def test_adapter_interface_and_abstention(monkeypatch,text,confidence,status):
    monkeypatch.setattr(speech,'readiness',lambda:(True,'Configured'))
    monkeypatch.setattr(speech,'_decode',lambda pcm:(text,confidence))
    result=speech.LocalSpeechRecognizer().transcribe(wav_data())
    assert result.status==status


def test_decoder_error_is_safe(monkeypatch):
    monkeypatch.setattr(speech,'readiness',lambda:(True,'Configured'))
    monkeypatch.setattr(speech,'_decode',Mock(side_effect=RuntimeError('private model path')))
    result=speech.LocalSpeechRecognizer().transcribe(wav_data())
    assert result.status=='error' and 'private' not in result.message


def test_vosk_local_interface_uses_words_confidence_and_bounded_chunks(tmp_path,monkeypatch):
    for name in ['am/final.mdl','conf/model.conf','graph/HCLG.fst']:
        file=tmp_path/name;file.parent.mkdir(parents=True,exist_ok=True);file.write_bytes(b'test fixture')
    monkeypatch.setenv('ROBOVAANI_VOSK_MODEL_DIR',str(tmp_path))
    decoder=Mock();decoder.AcceptWaveform.return_value=False
    decoder.FinalResult.return_value=json.dumps(dict(text='highlight the aorta',result=[dict(word='aorta',conf=.88)]))
    recognizer=Mock(return_value=decoder)
    monkeypatch.setitem(sys.modules,'vosk',SimpleNamespace(KaldiRecognizer=recognizer))
    monkeypatch.setattr(speech,'_model',lambda *args: 'model fixture')
    text,score=speech._decode(b'\x00\x00'*10000)
    assert text=='highlight the aorta' and score==.88
    decoder.SetWords.assert_called_once_with(True)
    recognizer.assert_called_once_with('model fixture',16000)
    assert max(len(call.args[0]) for call in decoder.AcceptWaveform.call_args_list)<=8000
