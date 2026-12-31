"""Restricted-beta security tests; no real IdP, student data or inference calls."""
from copy import deepcopy
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import Mock,MagicMock
import json,time
import pytest
import beta_security as beta
import app_security as access
from local_config import Settings

OPTIONS={'server.enableCORS':True,'server.enableXsrfProtection':True,'server.enableStaticServing':False,
         'server.maxUploadSize':10,'server.disconnectedSessionTTL':60}

@pytest.fixture
def restricted(monkeypatch):
    for key,value in dict(ROBOVAANI_DEPLOYMENT_MODE='beta',ROBOVAANI_AUTH_MODE='oidc',
         ROBOVAANI_ALLOW_NONLOCAL='1',ROBOVAANI_BETA_PUBLIC_URL='https://beta.example',
         ROBOVAANI_OIDC_ISSUER='https://issuer.example',ROBOVAANI_BETA_INGRESS_AUTHENTICATED='1',
         ROBOVAANI_STUDENT_SUBJECTS='alice,bob',ROBOVAANI_EDUCATOR_SUBJECTS='teacher',WEB_CONCURRENCY='1').items():
        monkeypatch.setenv(key,value)
    for key in ('OLLAMA_HOST','OLLAMA_DEBUG','ROBOVAANI_BETA_IDLE_SECONDS','ROBOVAANI_BETA_REQUESTS_PER_MINUTE','ROBOVAANI_BETA_CALLS_PER_MINUTE'):
        monkeypatch.delenv(key,raising=False)
    budget=beta.Budget();monkeypatch.setattr(beta,'_budget',budget);monkeypatch.setattr(access,'_budget',budget)
    beta.clear_identity();yield;beta.clear_identity()

def test_loopback_beta_never_bypasses_auth(restricted,monkeypatch):
    assert access.access_policy('127.0.0.1','student')
    monkeypatch.setenv('ROBOVAANI_AUTH_MODE','local')
    with pytest.raises(beta.SecurityError):access.access_policy('127.0.0.1','student')

@pytest.mark.parametrize('key,value',[
    ('ROBOVAANI_BETA_PUBLIC_URL','http://beta.example'),('ROBOVAANI_BETA_INGRESS_AUTHENTICATED','0'),
    ('OLLAMA_HOST','0.0.0.0:11434'),('OLLAMA_DEBUG','true'),('WEB_CONCURRENCY','2'),
    ('ROBOVAANI_BETA_REQUESTS_PER_MINUTE','999999'),('ROBOVAANI_BETA_IDLE_SECONDS','0'),
])
def test_unsafe_environment_fails_closed(restricted,monkeypatch,key,value):
    monkeypatch.setenv(key,value)
    with pytest.raises(beta.SecurityError):beta.validate_beta_runtime(Settings(),OPTIONS)

@pytest.mark.parametrize('key,value',[
    ('server.enableCORS',False),('server.enableXsrfProtection',False),('server.enableStaticServing',True),
    ('server.maxUploadSize',200),('server.disconnectedSessionTTL',120),
])
def test_unsafe_server_flags_rejected(restricted,key,value):
    with pytest.raises(beta.SecurityError):beta.validate_beta_runtime(Settings(),dict(OPTIONS,**{key:value}))

def test_safe_runtime_and_remote_model_refusal(restricted):
    beta.validate_beta_runtime(Settings(),OPTIONS)
    with pytest.raises(ValueError):Settings(ollama_url='https://model.example',allow_remote_ollama=True)

@pytest.mark.parametrize('ip',['0.0.0.0','::','192.168.1.4'])
def test_public_ollama_listener_refused(restricted,monkeypatch,ip):
    import psutil
    monkeypatch.setattr(psutil,'net_connections',lambda **kw:[SimpleNamespace(status=psutil.CONN_LISTEN,laddr=SimpleNamespace(ip=ip,port=11434))])
    with pytest.raises(beta.SecurityError):beta.verify_ollama_listener(Settings())

def test_private_listener_allowed_and_uninspectable_listener_denied(restricted,monkeypatch):
    import psutil
    monkeypatch.setattr(psutil,'net_connections',lambda **kw:[SimpleNamespace(status=psutil.CONN_LISTEN,laddr=SimpleNamespace(ip='127.0.0.1',port=11434))])
    beta.verify_ollama_listener(Settings())
    monkeypatch.setattr(psutil,'net_connections',Mock(side_effect=psutil.AccessDenied()))
    with pytest.raises(beta.SecurityError):beta.verify_ollama_listener(Settings())

@pytest.mark.parametrize('claims',[
    dict(sub='intruder',iss='https://issuer.example',exp=200),
    dict(sub='alice',iss='https://wrong.example',exp=200),
    dict(sub='alice',iss='https://issuer.example',exp=100),
    dict(sub='alice',iss='https://issuer.example'),
    dict(sub=['alice'],iss='https://issuer.example',exp=200),
])
def test_subject_issuer_and_expiry_verified(restricted,claims):
    with pytest.raises(beta.SecurityError):access.authorized_subject(claims,'student',now=100)

def test_role_allowlists_are_distinct(restricted):
    claims=dict(sub='alice',iss='https://issuer.example',exp=200)
    assert access.authorized_subject(claims,'student',now=100)=='alice'
    with pytest.raises(beta.SecurityError):access.authorized_subject(claims,'educator',now=100)

def test_auth_configuration_uses_https_exact_callback_and_nonplaceholder_secret(restricted,monkeypatch):
    import importlib.util,streamlit as st
    real=importlib.util.find_spec
    monkeypatch.setattr(importlib.util,'find_spec',lambda n:object() if n=='authlib' else real(n))
    monkeypatch.setattr(access,'verify_ollama_listener',lambda *_:None)
    monkeypatch.setattr(st,'get_option',lambda key:OPTIONS[key])
    config=dict(cookie_secret='abcdefghijklmnopqrstuvwxyz0123456789ABCDEFGHIJKLMNOPQRSTUVWXYZ',redirect_uri='https://beta.example/oauth2callback',client_id='test-id',client_secret='test-only-secret',server_metadata_url='https://issuer.example/.well-known/openid-configuration')
    monkeypatch.setattr(st,'secrets',{'auth':config})
    assert access.auth_ready('127.0.0.1')
    config['redirect_uri']='http://beta.example/oauth2callback';assert not access.auth_ready('127.0.0.1')
    config['redirect_uri']='https://beta.example/oauth2callback';config['cookie_secret']='x'*64
    assert not access.auth_ready('127.0.0.1')

def test_account_switch_and_idle_expiry_clear_student_state(restricted):
    state={};a=beta.bind_session(state,'alice','https://issuer.example',expires=5000,now=100)
    state.update(pdf_session=object(),visual_audio=b'private',workflow_result={'answer':'private'},bm_recent_prompts=['private'])
    beta.bind_session(state,'alice','https://issuer.example',expires=5000,now=101)
    assert state['workflow_result']
    b=beta.bind_session(state,'bob','https://issuer.example',expires=5000,now=102)
    assert a!=b and 'workflow_result' not in state and 'visual_audio' not in state
    state['question_input']='private'
    assert beta.session_expired(state,now=1902)
    beta.bind_session(state,'bob','https://issuer.example',expires=5000,now=1902)
    assert 'question_input' not in state and 'bob' not in str(state)

def test_idle_heartbeat_purges_without_inference(restricted,monkeypatch):
    surface=MagicMock();surface.session_state={}
    beta.bind_session(surface.session_state,'alice',expires=100,now=1)
    surface.session_state['audio']=b'private'
    monkeypatch.setattr(beta.time,'time',lambda:101)
    surface.fragment.side_effect=lambda **kw:lambda fn:fn
    beta.session_watchdog(surface)
    assert not surface.session_state
    surface.rerun.assert_called_once()

def test_budget_is_per_user_across_sessions_and_expires():
    now=[0];budget=beta.Budget(clock=lambda:now[0])
    for _ in range(6):budget.consume('same-verified-user','requests',6)
    with pytest.raises(beta.SecurityError):budget.consume('same-verified-user','requests',6)
    budget.consume('other-user','requests',6)
    now[0]=61;budget.consume('same-verified-user','requests',6)
    assert len(budget.windows)==1

def test_active_requests_are_bounded_and_released():
    budget=beta.Budget()
    with budget.request('a',6):
        with pytest.raises(beta.SecurityError):
            with budget.request('a',6):pass
        with budget.request('b',6):
            with pytest.raises(beta.SecurityError):
                with budget.request('c',6):pass
    assert not budget.active
    with pytest.raises(RuntimeError):
        with budget.request('a',6):raise RuntimeError('fixture')
    assert not budget.active

def test_missing_authenticated_context_cannot_infer(restricted,monkeypatch):
    import ollama_client
    transport=Mock();monkeypatch.setattr(ollama_client.requests,'Session',transport)
    with pytest.raises(ollama_client.OllamaError,match='Authenticated'):ollama_client.OllamaClient().generate('private')
    transport.assert_not_called()

def test_beta_model_queue_is_nonblocking(restricted,monkeypatch):
    import ollama_client
    beta.bind_session({},'alice',expires=time.time()+60)
    transport=Mock();monkeypatch.setattr(ollama_client.requests,'Session',transport)
    assert ollama_client._REQUEST_LIMITER.acquire(blocking=False)
    try:
        start=time.monotonic()
        with pytest.raises(ollama_client.OllamaError,match='busy'):ollama_client.OllamaClient().generate('private')
        assert time.monotonic()-start<1
    finally:ollama_client._REQUEST_LIMITER.release()
    transport.assert_not_called()

def test_model_call_budget_covers_translations_and_reviews(restricted,monkeypatch):
    beta.bind_session({},'alice',expires=time.time()+60)
    monkeypatch.setenv('ROBOVAANI_BETA_CALLS_PER_MINUTE','2')
    beta.charge_inference();beta.charge_inference()
    with pytest.raises(beta.SecurityError):beta.charge_inference()

def test_late_answer_cannot_be_committed_after_identity_switch(restricted):
    from workflow import run_workflow
    state={};beta.bind_session(state,'alice',expires=time.time()+60)
    engine=Mock();engine.classify.return_value=dict(subject='Physics',chapter='Motion',difficulty='Easy')
    def answer(*_):
        beta.bind_session(state,'bob',expires=time.time()+60)
        return {'final_answer':'private old answer'}
    result=run_workflow('Explain inertia.',engine,answer,state)
    assert result['answer'] is None and 'session changed' in result['error']
    assert 'private old answer' not in str(state)

def test_public_errors_hide_student_text_and_credentials(restricted):
    text=access.safe_error(RuntimeError('token=secret student name C:\\private\\student.pdf https://secret.example'))
    assert not any(word in text for word in ('student','secret','token','private'))
    assert access.safe_error(beta.SecurityError('The beta tutor is busy.'))=='The beta tutor is busy.'

@pytest.mark.parametrize('permission,local',[(False,True),(True,False)])
def test_forged_disabled_pdf_button_cannot_bypass_server_gate(monkeypatch,permission,local):
    import multimodal_ui,rag_streamlit
    surface=MagicMock();surface.session_state={};surface.file_uploader.return_value=[]
    surface.button.side_effect=lambda label,**kw:label=='Load selected PDFs'
    surface.checkbox.side_effect=lambda label,**kw:permission
    monkeypatch.setattr(multimodal_ui,'st',surface);monkeypatch.setattr(rag_streamlit,'local_display_allowed',lambda:local)
    parser=Mock();monkeypatch.setattr(multimodal_ui,'extract_pdf',parser)
    multimodal_ui.controls();parser.assert_not_called();surface.error.assert_called_once()

def test_no_beta_visual_inputs_enter_shared_cache(restricted,tmp_path,monkeypatch):
    from streamlit.testing.v1 import AppTest
    from visual_learning import streamlit_ui as visuals
    for name in ('_build','_context','_render'):
        original=getattr(visuals,name)
        wrapped=Mock(wraps=original.__wrapped__)
        cached=Mock(side_effect=AssertionError('Private beta data reached a shared cache'))
        cached.__wrapped__=wrapped
        monkeypatch.setattr(visuals,name,cached)
    app=AppTest.from_string('from visual_learning.streamlit_ui import show_visual_explanation\nshow_visual_explanation("Plot y=x^2-4.",{"status":"ok"})').run(timeout=30)
    assert not app.exception
    labels={item.label for item in app.get('download_button')}
    assert labels=={'Download visual PNG','Download visual SVG'},[i.value for i in app.info]
    for name in ('_build','_context','_render'):
        cached=getattr(visuals,name);cached.assert_not_called();cached.__wrapped__.assert_called_once()

def test_authless_beta_ui_stops_before_questions_or_models(restricted,monkeypatch):
    from streamlit.testing.v1 import AppTest
    import classification,answer_generator
    monkeypatch.setattr(access,'auth_ready',lambda *_:False)
    loader=Mock(side_effect=AssertionError('No weights before authentication'))
    monkeypatch.setattr(classification,'load_models',loader)
    app=AppTest.from_file(str(Path(answer_generator.__file__).with_name('unified_classifier_app.py'))).run(timeout=30)
    assert not app.exception and app.error and not app.text_area
    loader.assert_not_called()

def test_authenticated_app_switches_accounts_and_logout_clears_data(restricted,monkeypatch):
    from streamlit.testing.v1 import AppTest
    import streamlit as st,classification,answer_generator
    claims=dict(sub='alice',iss='https://issuer.example',exp=time.time()+3600)
    user=SimpleNamespace(is_logged_in=True,get=claims.get)
    monkeypatch.setattr(st,'user',user)
    monkeypatch.setattr(access,'auth_ready',lambda *_:True)
    logout=Mock();monkeypatch.setattr(st,'logout',logout)
    loader=Mock(side_effect=AssertionError('Opening the UI must not load models'))
    monkeypatch.setattr(classification,'load_models',loader)
    app=AppTest.from_file(str(Path(answer_generator.__file__).with_name('unified_classifier_app.py'))).run(timeout=30)
    assert not app.exception and app.text_area
    app.text_area(key='question_input').input('Private draft from Alice').run()
    claims['sub']='bob';app.run()
    assert not app.exception and app.text_area(key='question_input').value==''
    app.button(key='security_logout').click().run()
    logout.assert_called_once()
    assert not app.text_area and 'question_input' not in app.session_state
    loader.assert_not_called()

def test_server_configuration_and_secret_ignore_rules():
    import tomllib
    root=Path(__file__).resolve().parents[1]
    config=tomllib.loads((root/'.streamlit/config.toml').read_text('utf-8'))
    assert config['server']['maxUploadSize']==10 and config['server']['disconnectedSessionTTL']==60
    assert config['server']['enableXsrfProtection'] and config['server']['enableCORS']
    assert config['server']['enableStaticServing'] is False and config['client']['showErrorDetails']=='none'
    ignored=(root/'.gitignore').read_text('utf-8')
    assert '.streamlit/secrets.toml' in ignored and '.env.*' in ignored

def test_beta_launcher_uses_public_origin_for_cors_without_exposing_ollama(restricted,monkeypatch):
    import sys,streamlit as st,run_app
    monkeypatch.setattr(sys,'argv',['run_app','--host','127.0.0.1'])
    monkeypatch.setattr(st,'get_option',lambda key:OPTIONS[key])
    monkeypatch.setattr(beta,'verify_ollama_listener',lambda *_:None)
    monkeypatch.setattr(run_app,'auth_ready',lambda *_:True)
    monkeypatch.setattr(run_app,'readiness',lambda *_:dict(can_start=True,warnings=[]))
    launch=Mock(return_value=0);monkeypatch.setattr(run_app.subprocess,'call',launch)
    assert run_app.main()==0
    command=launch.call_args.args[0]
    assert '--browser.serverAddress=beta.example' in command
    assert '--browser.serverPort=443' in command
    assert '--server.address=127.0.0.1' in command
    assert not any('11434' in argument for argument in command)
