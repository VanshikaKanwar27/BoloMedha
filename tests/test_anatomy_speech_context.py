"""Registry-derived recognition context, OOV safety and unknown-word abstention."""
import json,sys
from types import SimpleNamespace
from unittest.mock import Mock
import pytest
from visual_learning import build_visual
from visual_learning.anatomy_commands import speech_phrases,parse_command
from visual_learning import anatomy_speech as speech
from test_anatomy_commands import wav_data


def test_context_contains_supported_commands_for_whole_diagram():
    spec=build_visual('Draw the human heart.').spec
    phrases=speech_phrases(spec)
    assert '[unk]' in phrases and 'highlight the mitral valve' in phrases
    assert 'show the aorta' in phrases and 'circle the left ventricle' in phrases
    assert 'highlight the pulmonary artery' in phrases and 'clear highlights' in phrases
    assert 'select the right atrium' in phrases and 'remove the aorta highlight' in phrases
    assert 'and mitral valve' in phrases and 'aorta and' in phrases
    assert 'highlight the cochlea' not in phrases
    assert 'highlight the valve' not in phrases
    assert not parse_command('highlight aorta and an unknown valve',spec).valid
    assert len(phrases)<4096


def test_context_is_selected_diagram_dependent():
    ear=speech_phrases(build_visual('Draw the human ear.').spec)
    assert 'highlight the cochlea' in ear and 'highlight the mitral valve' not in ear


def test_unknown_word_never_applies_even_with_high_score(monkeypatch):
    monkeypatch.setattr(speech,'readiness',lambda:(True,'fixture'))
    monkeypatch.setattr(speech,'_decode',lambda *args:('[unk] highlight the mitral valve',1.0))
    result=speech.LocalSpeechRecognizer().transcribe(wav_data(),phrases=['[unk]','highlight the mitral valve'])
    assert result.status=='unknown_speech'
    assert speech.MIN_WORD_CONFIDENCE==.75


def test_context_decoder_excludes_whole_out_of_vocabulary_phrase(tmp_path,monkeypatch):
    for name in ['am/final.mdl','conf/model.conf','graph/HCLG.fst']:
        p=tmp_path/name;p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(b'fixture')
    monkeypatch.setenv('ROBOVAANI_VOSK_MODEL_DIR',str(tmp_path))
    model=Mock();model.vosk_model_find_word.side_effect=lambda word:-1 if word=='unknownanatomy' else 1
    decoder=Mock();decoder.AcceptWaveform.return_value=False
    decoder.FinalResult.return_value=json.dumps(dict(text='',result=[]))
    monkeypatch.setattr(speech,'_model',lambda *args:model)
    monkeypatch.setitem(sys.modules,'vosk',SimpleNamespace(KaldiRecognizer=lambda *args:decoder))
    speech._decode(b'\x00\x00'*10000,['[unk]','highlight the aorta','highlight the unknownanatomy valve'])
    grammar=json.loads(decoder.SetGrammar.call_args.args[0])
    assert '[unk]' in grammar and 'highlight the aorta' in grammar
    assert not any('unknownanatomy' in phrase for phrase in grammar)
    assert 'highlight the valve' not in grammar
