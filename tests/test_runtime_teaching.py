import copy,json,os,time,threading
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from unittest.mock import Mock
import pytest
from answer_generator import generate_answer_result
from visual_learning import build_visual
from visual_learning.maths import function_data
from visual_learning.contracts import answer_contract,agreement_check
from question_tasks import requested_outputs
from app_security import access_policy,local_host,safe_error
from local_config import get_settings,Settings


@pytest.mark.parametrize('q,roots,vertex,tangent',[
 ('Plot y=x^2-6*x+8 with roots, vertex and tangent at x=4.',[2,4],(3,-1),(4,0,2)),
 ('Graph y=2*x^2+4*x-6 with roots, vertex and tangent at x=-2.',[-3,1],(-1,-8),(-2,-6,-4)),
 ('Plot y=-x^2+4*x+5 with roots, vertex and tangent at x=3.',[-1,5],(2,9),(3,8,-2)),
])
def test_worked_roots_vertex_tangent_and_markers(q,roots,vertex,tangent):
    a=generate_answer_result(q,client=Mock(),prefer_local=True)
    assert a['status']=='ok',a.get('verification')
    assert a['outputs']['real_roots']==', '.join(f'{x:g}' for x in roots)
    assert a['outputs']['vertex']==f'({vertex[0]}, {vertex[1]})'
    text=' '.join(a['steps']);assert 'Factor' in text and 'Point-slope' in text and 'Differentiate' in text
    data=function_data(build_visual(q).spec)
    assert data['vertices'][0][1:]==vertex and (data['tangent']['x'],data['tangent']['y'],data['tangent']['slope'])==tangent
    from visual_learning.rendering import render_visual
    svg=render_visual(build_visual(q).spec).svg
    assert b'vertex' in svg and b'tangent point' in svg


def test_intersections_are_solved_and_default_window_includes_requested_features():
    q='Graph y=x^2 and y=6*x with roots and intersections.'
    a=generate_answer_result(q,client=Mock(),prefer_local=True)
    assert a['status']=='ok' and '(6, 36)' in a['outputs']['intersections']
    assert build_visual(q).spec.data['domain'][1]>=6
    assert 'f(x)=g(x)' in ' '.join(a['steps'])


def test_negative_quadratic_coefficient_substitution_is_parenthesized():
    a=generate_answer_result('Plot y=x^2-2*x-1 with roots.',client=Mock(),prefer_local=True)
    assert a['status']=='ok' and '(-2)^2' in ' '.join(a['steps'])


@pytest.mark.parametrize('claim',['The roots are 0 and 1.','The vertex is (0,0).','The tangent point is (1,1).'])
def test_right_output_slots_cannot_hide_wrong_coordinates(claim):
    q='Plot y=x^2-6*x+8 with roots, vertex and tangent at x=4.'
    contract=answer_contract(q,requested_outputs(q));a=copy.deepcopy(contract.candidate);a['concept']=claim
    assert not agreement_check(a,contract)['valid']


@pytest.mark.parametrize('q',['Plot y=x with vertex.','Plot y=x^2 with intersections.','Graph y=x^2 and y=x with tangent at x=1.'])
def test_unsupported_or_ambiguous_requested_features_are_disclosed(q):
    assert build_visual(q).spec is None


def test_explicit_window_is_preserved_but_written_roots_are_complete():
    q='Plot y=x^2-10*x+21 from 0 to 4 with roots and vertex.'
    a=generate_answer_result(q,client=Mock(),prefer_local=True)
    assert a['status']=='ok' and a['outputs']['real_roots']=='3, 7'
    assert build_visual(q).spec.data['domain']==[0,4]
    assert 'outside' in ' '.join(a['steps'])


@pytest.mark.parametrize('topology', ['series','parallel'])
def test_circuit_equations_and_units_remain_consistent(topology):
    q=f'Draw three resistors of 4 ohm, 6 ohm and 2 ohm in {topology} across 24 V.'
    a=generate_answer_result(q,client=Mock(),prefer_local=True)
    assert a['status']=='ok' and not a['math_validation']['incorrect']
    from visual_learning.physics import circuit_values
    facts=circuit_values(build_visual(q).spec.data)
    assert float(a['outputs']['total_current'].split()[0])==pytest.approx(facts['total_current'])
    assert all('\\mathrm' in s for s in a['steps'] if 'Resistor ' in s)


@pytest.mark.parametrize('host',['localhost','127.0.0.1','::1'])
def test_local_defaults_preserved(monkeypatch,host):
    monkeypatch.delenv('ROBOVAANI_AUTH_MODE',raising=False)
    assert local_host(host) and access_policy(host,'student') is False


@pytest.mark.parametrize('host',['0.0.0.0','::',None,'192.168.1.3','example.org'])
def test_nonlocal_access_refused_without_explicit_auth(monkeypatch,host):
    monkeypatch.delenv('ROBOVAANI_AUTH_MODE',raising=False)
    with pytest.raises(ValueError): access_policy(host,'educator')


def test_oidc_requires_both_opt_in_and_per_role_allowlist(monkeypatch):
    monkeypatch.setenv('ROBOVAANI_AUTH_MODE','oidc');monkeypatch.setenv('ROBOVAANI_ALLOW_NONLOCAL','1')
    monkeypatch.delenv('ROBOVAANI_EDUCATOR_SUBJECTS',raising=False)
    with pytest.raises(ValueError):access_policy('0.0.0.0','educator')
    monkeypatch.setenv('ROBOVAANI_EDUCATOR_SUBJECTS','approved-id')
    assert access_policy('0.0.0.0','educator') is True
    with pytest.raises(ValueError):access_policy('0.0.0.0','student')


def test_remote_ollama_is_opt_in_and_requires_tls():
    with pytest.raises(ValueError): Settings(ollama_url='https://model.example')
    with pytest.raises(ValueError): Settings(ollama_url='http://model.example',allow_remote_ollama=True)
    assert Settings(ollama_url='https://model.example',allow_remote_ollama=True).allow_remote_ollama
    with pytest.raises(ValueError):Settings(ollama_url='https://user:secret@model.example',allow_remote_ollama=True)


def test_relative_models_path_is_independent_of_working_directory(monkeypatch,tmp_path):
    from local_config import BASE
    monkeypatch.setenv('ROBOVAANI_MODELS_DIR','01_educational_models/models');monkeypatch.chdir(tmp_path)
    assert get_settings().models==BASE/'models'


def test_errors_do_not_expose_user_paths_or_endpoint_credentials():
    value=safe_error('Failed C:\\Users\\private-person\\models\\x.bin; https://user:token@service.example/api')
    assert 'private-person' not in value and 'token' not in value and 'service.example' not in value


def test_readiness_reports_missing_models_without_downloading(monkeypatch,tmp_path):
    import run_app
    monkeypatch.setattr(run_app,'get_settings',lambda:Settings(models=tmp_path))
    result=run_app.readiness('student',probe_ollama=False)
    assert not result['ready'] and not result['can_start'] and 'classifier' in str(result['errors'])


def test_missing_dependencies_are_reported_before_pipeline_imports(monkeypatch):
    import run_app
    monkeypatch.setattr(run_app.importlib.util,'find_spec',lambda _:None)
    result=run_app.readiness('student',probe_ollama=False)
    assert not result['can_start'] and all('Missing dependency' in e for e in result['errors'])


def test_ollama_requests_are_serialized_and_telemetry_is_thread_local(monkeypatch):
    import ollama_client
    active=0;peak=0;lock=threading.Lock()
    def post(*a,**kw):
        nonlocal active,peak
        with lock:active+=1;peak=max(peak,active)
        time.sleep(.03)
        with lock:active-=1
        response=Mock(status_code=200);response.json.return_value={'response':'{}','done':True};return response
    session=Mock();session.post.side_effect=post;session.__enter__=Mock(return_value=session);session.__exit__=Mock(return_value=None)
    monkeypatch.setattr(ollama_client.requests,'Session',lambda:session)
    client=ollama_client.OllamaClient()
    def run(i):
        client.generate(str(i));return client.last_generation.copy()
    with ThreadPoolExecutor(max_workers=3) as pool: rows=list(pool.map(run,range(3)))
    assert peak==1 and len(rows)==3 and max(r['queue_wait_seconds'] for r in rows)>.02


def test_nonlocal_ui_stops_before_loading_weights(monkeypatch):
    import streamlit as st,classification
    from streamlit.testing.v1 import AppTest
    original=st.get_option
    monkeypatch.setattr(st,'get_option',lambda key:'0.0.0.0' if key=='server.address' else original(key))
    monkeypatch.delenv('ROBOVAANI_AUTH_MODE',raising=False)
    loader=Mock(side_effect=AssertionError('Must not load before authentication'))
    monkeypatch.setattr(classification,'load_models',loader)
    app=AppTest.from_file(str(Path(__file__).resolve().parents[1]/'01_educational_models/src/unified_classifier_app.py')).run(timeout=30)
    assert not app.exception and app.error and not app.text_area
    loader.assert_not_called()
