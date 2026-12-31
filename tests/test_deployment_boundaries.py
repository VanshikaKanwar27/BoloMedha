"""Targeted deployment guards. Synthetic audio is not real microphone evidence."""
import json
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import Mock
import pytest
import requests
from multilingual.translation import translate_text,question_form
from multilingual.text import protect
from multilingual.terminology import PRESERVED_TERMS
from ollama_client import OllamaClient,OllamaTruncatedError

def language_client(text):
    client=Mock()
    client.settings=SimpleNamespace(ollama_url='http://127.0.0.1:11434',ollama_model='qwen2.5:3b')
    client.generate.return_value=json.dumps({'text':text})
    return client

@pytest.mark.parametrize('source,target,result',[
    ('धारा क्या है?','en','Explain current kya hai.'),
    ('Explain inertia.','hi','जड़त्व की व्याख्या। F=ma'),
    ('Explain inertia.','hi','यह कथन बिना किसी नई जानकारी के बार बार दोहराया जाता है। '*4),
])
def test_unreliable_translation_is_rejected_once(source,target,result):
    client=language_client(result)
    with pytest.raises(ValueError):translate_text(source,target,client=client)
    client.generate.assert_called_once()

def test_safe_translation_keeps_formula_link_and_unverified_status():
    source='Explain F=ma using [R1](https://example.org/lesson).'
    locked=protect(source,terms=PRESERVED_TERMS)
    client=language_client('यह व्याख्या है: '+locked.masked)
    result=translate_text(source,'hi',client=client)
    assert 'F=ma' in result['text'] and '[R1](https://example.org/lesson)' in result['text']
    assert result['verified'] is False

@pytest.mark.parametrize('text',['Explain current kya hai.','Find the roots निकालो।'])
def test_edited_interpretation_must_be_english(text):
    assert not question_form(text)

@pytest.mark.parametrize('question',['Human heart ka diagram dikhao.','मानव हृदय का चित्र दिखाओ।'])
def test_manual_english_choice_does_not_bypass_confirmation(tmp_path,question):
    from streamlit.testing.v1 import AppTest
    script=tmp_path/'confirmation.py'
    script.write_text('import streamlit as st\nfrom multilingual.streamlit_ui import canonical_question\nfrom multilingual.config import LanguagePreferences\nq,ready=canonical_question(st,'+repr(question)+',LanguagePreferences(input_language="en"))\nst.write("READY="+str(ready))\n',encoding='utf-8')
    app=AppTest.from_file(str(script)).run(timeout=30)
    assert not app.exception
    assert any('READY=False' in item.value for item in app.markdown)
    assert any(item.label=='Prepare English interpretation' for item in app.button)

def local_transport(monkeypatch,envelope):
    response=Mock(status_code=200)
    response.json.return_value=envelope
    session=Mock()
    session.__enter__=Mock(return_value=session)
    session.__exit__=Mock(return_value=None)
    session.post.return_value=response
    monkeypatch.setattr(requests,'Session',lambda:session)
    return session,response

@pytest.mark.parametrize('envelope',[
    {'response':'partial'}, {'response':'partial','done':None},
    {'response':'partial','done':1}, {'response':'','done':True,'done_reason':'length'},
])
def test_missing_completion_never_becomes_an_answer(monkeypatch,envelope):
    local_transport(monkeypatch,envelope)
    with pytest.raises(OllamaTruncatedError) as error:OllamaClient().generate('Explain inertia.',answer=True)
    assert error.value.response==envelope['response']

def test_timeout_keeps_classification_and_allows_only_explicit_retry(monkeypatch):
    from workflow import run_workflow
    session,response=local_transport(monkeypatch,{'response':'Complete answer','done':True})
    session.post.side_effect=[requests.Timeout(),response]
    engine=Mock()
    engine.classify.return_value=dict(subject='Physics',chapter='Work Power & Energy',difficulty='Easy')
    client=OllamaClient();state={}
    def answer(*_):return {'final_answer':client.generate('Explain inertia.',answer=True)}
    first=run_workflow('Explain inertia.',engine,answer,state)
    assert 'timed out' in first['error'] and first['classification']
    assert first['answer'] is None and not state['workflow_busy'] and session.post.call_count==1
    assert run_workflow('Explain inertia.',engine,answer,state)['answer']['final_answer']=='Complete answer'
    engine.classify.assert_called_once()
    assert session.post.call_count==2

def test_two_truncations_are_bounded_and_fragments_are_not_final_answers():
    from answer_generator import generate_answer_result
    client=Mock();fragment='{"concept":"unfinished'
    client.generate.side_effect=OllamaTruncatedError(fragment,{'done_reason':'length'})
    result=generate_answer_result('Explain inertia.',client=client)
    assert client.generate.call_count==2
    assert result['status']=='uncertain' and result['verification']['status']=='failed'
    assert fragment not in result['final_answer']

def test_audio_exact_limits_and_rejected_excess():
    from test_anatomy_commands import wav_data
    from visual_learning.anatomy_speech import validate_audio,MAX_AUDIO_BYTES,MAX_SECONDS
    assert (MAX_AUDIO_BYTES,MAX_SECONDS)==(512*1024,15)
    assert len(validate_audio(wav_data(seconds=15))[0])==15*16000*2
    for bad in (wav_data(seconds=15.01),b'x'*(MAX_AUDIO_BYTES+1),wav_data()[:-10]):
        with pytest.raises(ValueError):validate_audio(bad)

def test_pdf_rejects_oversized_payload_before_parsing():
    from session_documents import extract_pdf,MAX_FILE_BYTES,DocumentError
    assert MAX_FILE_BYTES==10*1024*1024
    with pytest.raises(DocumentError,match='10 MiB'):
        extract_pdf('oversized.pdf',b'%PDF-'+b'x'*MAX_FILE_BYTES,permitted=True)

@pytest.mark.parametrize('sizes',[[1]*5,[7*1024*1024]*3],ids=['five-files','over-20-mib'])
def test_pdf_batch_limits_reject_before_extraction(monkeypatch,sizes):
    from unittest.mock import MagicMock
    import multimodal_ui,rag_streamlit
    surface=MagicMock();surface.session_state={}
    surface.file_uploader.return_value=[SimpleNamespace(size=size) for size in sizes]
    surface.checkbox.side_effect=lambda label,**kw:label.startswith('I have permission')
    surface.button.side_effect=lambda label,**kw:label=='Load selected PDFs'
    monkeypatch.setattr(multimodal_ui,'st',surface)
    monkeypatch.setattr(rag_streamlit,'local_display_allowed',lambda:True)
    extractor=Mock();monkeypatch.setattr(multimodal_ui,'extract_pdf',extractor)
    multimodal_ui.controls()
    extractor.assert_not_called();surface.error.assert_called_once()
    assert not surface.session_state['pdf_session'].documents
