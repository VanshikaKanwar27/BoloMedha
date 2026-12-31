"""Reliability/performance regressions; no gold labels or fitted artifacts."""
import copy
import json
import os
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import Mock

import pytest

from answer_generator import generate_answer_result
from answer_quality import parse_answer,remove_model_images
from classification import chapter_prompt
from chapter_taxonomy import CHAPTERS
from ollama_client import OllamaError
from routing_policy import curriculum_labels
from visual_learning import build_visual
from visual_learning.consistency import check_function_chapter
from visual_learning.context import task_context,curriculum_question
from visual_learning.contracts import answer_contract,agreement_check,visual_input_notice
from question_tasks import requested_outputs
from answer_verification import check_concepts
from workflow import run_workflow


@pytest.mark.parametrize('text,bad',[
    ('The stoichiometric coefficients indicate that the reaction is exothermic and the forward reaction is favored under standard conditions.',True),
    ('The coefficients prove this reaction is endothermic.',True),
    ('Stoichiometry shows the forward reaction is favoured under standard conditions.',True),
    ('The coefficients alone do not establish whether this reaction is exothermic.',False),
    ('The reaction has a supplied negative enthalpy, so it is exothermic.',False),
    ('There are fewer gas molecules on the products side; compression favours products. K is unchanged at fixed temperature.',False),
])
def test_coefficients_do_not_prove_heat_flow_or_standard_favourability(text,bad):
    q='Explain pressure changes and K for gas equilibrium at constant temperature.'
    result=check_concepts(q,dict(concept='Equilibrium',steps=[text],final_answer='K remains unchanged at constant temperature.'))
    assert any(i['code']=='unsupported_thermochemistry' for i in result['issues'])==bad


def test_wrong_thermochemistry_triggers_one_bounded_answer_correction():
    q='For N2(g) + 3H2(g) ⇌ 2NH3(g), explain the effect of increasing pressure on equilibrium position and K at constant temperature.'
    good=dict(concept='Gas equilibrium',steps=['There are four moles of gas on the reactant side and two on the product side. Compression favours products; K is unchanged at fixed temperature.'],
              final_answer='Increasing pressure favours NH3 on the products side. K remains unchanged at constant temperature.',uncertainty='',status='ok')
    bad=copy.deepcopy(good);bad['steps']=['The stoichiometric coefficients indicate that the reaction is exothermic and the forward reaction is favored under standard conditions.']
    client=Mock();client.generate.side_effect=[json.dumps(bad),json.dumps(good)]
    result=generate_answer_result(q,client=client)
    assert client.generate.call_count==2 and result['quality_repair']['correction_attempts']==1
    assert result['status']=='ok' and 'exothermic' not in result['markdown']
    assert any(i['code']=='unsupported_thermochemistry' for i in result['quality_repair']['initial_issues'])


@pytest.mark.parametrize('q',[
    'Plot y=x^2-4 with roots and tangent at x=1.',
    'Show a Punnett square for Aa × Aa.',
    'Draw two resistors of 6 ohm and 3 ohm in parallel across 12 V.',
    'Draw two resistors of 6 ohm and 3 ohm in series across 12 V.',
    'Draw three resistors of 2 ohm and 4 ohm and 6 ohm in parallel across 12 V.',
    'Draw two resistors of 6 ohm and 3 ohm in series.',
    'Visualize bubble sort on [9,3,7,1] after every pass.',
    'Visualize selection sort on [1e2,2e1,3] after every pass.',
    'Visualize binary search for target=8 in [1,3,5,8,10].',
    'Visualize binary search for target=9 in [1,3,5,8,10].',
    'Show a reaction-energy diagram with reactants=10 kJ/mol, products=-20 kJ/mol, transition state=50 kJ/mol.',
])
def test_local_first_uses_same_checks_and_supplied_facts_without_ollama(q):
    client=Mock(side_effect=AssertionError('No model answer required'))
    result=generate_answer_result(q,client=client,prefer_local=True)
    assert result['status']=='ok',result.get('verification')
    assert result['verification']['status']=='passed_limited'
    assert result['quality_repair']['generation_attempts']==0 and result['quality_repair']['correction_attempts']==0
    assert result['answer_source']=='validated local calculation'
    assert result['visual_validation']['valid'] and not result['completeness']['issues']
    client.generate.assert_not_called()
    assert result['timings']['answer_total_ms']>=result['timings']['verification_ms']>=0
    assert 'not certified' in result['uncertainty']


def test_local_first_does_not_bypass_failed_checks(monkeypatch):
    import answer_generator
    monkeypatch.setattr(answer_generator,'agreement_check',lambda *_:dict(checked=True,issues=[dict(code='synthetic_failure',message='Reference check failed')]))
    client=Mock()
    result=generate_answer_result('Show the Tt × Tt Punnett square.',client=client,prefer_local=True)
    assert result['status']=='uncertain' and result['verification']['status']=='failed'
    assert 'local reference did not pass' in result['uncertainty']
    assert result.get('rejected_draft') and 'No complete verified replacement' in result['final_answer']
    client.generate.assert_not_called()


@pytest.mark.parametrize('q',[
    'Plot y=x^2-4 with roots and tangent at x=1 and calculate its area.',
    'Show Tt x Tt Punnett square and explain linkage.',
    'Visualize bubble sort on [2,1] and provide Python code.',
    'Visualize binary search for the first occurrence of target=2 in [1,2,2,3].',
    'Plot y=x^2-4 with roots and tangent at x=1 and give its range.',
    'Draw two resistors of 6 ohm and 3 ohm in series across 12 V and calculate energy consumed.',
])
def test_unknown_extra_requests_do_not_get_a_smaller_local_answer(q):
    assert answer_contract(q,requested_outputs(q)) is None


def test_split_biology_chapters_have_full_definitions_in_all_prompt_paths():
    labels=curriculum_labels('Biology',CHAPTERS['Biology'])
    prompt=chapter_prompt('An inheritance task.','Biology',labels)
    assert 'Mendelian inheritance, monohybrid and dihybrid crosses' in prompt
    assert 'transcription to RNA' in prompt and 'Hardy-Weinberg' in prompt
    assert len(labels)==24


@pytest.mark.parametrize('q', ['Show Aa × aa Punnett square.','Display the Bb x Bb monohybrid cross.'])
def test_semantic_context_is_derived_from_structure_not_example_labels(q):
    context=task_context(q)
    assert context['kind']=='punnett' and 'Mendelian' in context['operations']
    assert 'chapter' not in context and 'subject' not in context
    assert context['inputs']['parents']!=['Tt','Tt']
    assert 'Validated task facts' in curriculum_question(q)


@pytest.mark.parametrize('q',[
    'Draw two resistors of 6 ohm and 3 ohm in parallel across 12 V.',
    'Show a reaction-energy diagram with reactants=10 kJ/mol, products=-20 kJ/mol, transition state=50 kJ/mol.',
    'Visualize binary search for target=8 in [1,3,5,8,10].',
])
def test_unaffected_chapter_policies_keep_original_review_question(q):
    assert task_context(q) is not None
    assert curriculum_question(q)==q


@pytest.mark.parametrize('q,flag',[
    ('Plot y=x^2+2 with tangent at x=0.',True),
    ('Graph y=3*x^2-1 with tangent at x=2.',True),
    ('Graph y=2*x+1 with tangent at x=2.',False),
    ('Graph y=2*x+1.',False),
])
def test_nonlinear_tangent_warning_is_general_and_never_changes_label(q,flag):
    result=check_function_chapter(q,'Mathematics','Straight Lines')
    assert bool(result)==flag
    if result: assert result['status']=='needs_review' and result['conflict_scope']=='chapter'
    assert check_function_chapter(q,'Mathematics','Differentiation') is None


def test_chapter_review_gets_context_but_trained_model_keeps_original_text():
    from classification import Classifier,ModelBundle
    q='Plot y=x^2+2 with tangent at x=0.'
    fitted=SimpleNamespace(classes_=['Straight Lines','Differentiation'],predict=Mock(return_value=['Straight Lines']))
    client=Mock();client.chapter.return_value='Differentiation'
    result=Classifier(ModelBundle(None,None,fitted,None,None),client).predict_chapter(q,'Mathematics')
    assert result[0]=='Differentiation'
    fitted.predict.assert_called_once_with([q])
    assert 'polynomial_degrees' in client.chapter.call_args.args[0] and 'differentiate the supplied curve' in client.chapter.call_args.args[0]


@pytest.mark.parametrize('q',[
    'Visualize bubble sort [3,1] or [5,2].',
    'Visualize bubble sort [] or [5,2].',
    'Visualize selection sort on [[2,1]].',
    'Visualize bubble sort and selection sort on [2,1].',
    'Visualize binary search for target=2 on [True,2].',
    'Visualize bubble sort [1e309,2].',
])
def test_ambiguous_or_invalid_algorithm_inputs_never_choose_a_partial_input(q):
    assert build_visual(q).spec is None
    assert visual_input_notice(q) is not None


@pytest.mark.parametrize('q',[
    'Draw a parallel resistor circuit.',
    'Draw two resistors of 6 ohm and 3 ohm in series and calculate total current.',
    'Show a Punnett square.',
    'Draw a distance-time graph.',
    'Plot velocity versus time.',
    'Calculate the acceleration of a body under a force.',
    'Find the angle in [IMAGE].',
    'Plot a quadratic function with roots.',
    'Graph a linear function.',
])
def test_all_preflight_clarifications_run_before_model_loading(q):
    factory=Mock(side_effect=AssertionError('No weights should load'))
    answer=Mock(side_effect=AssertionError('No inference'))
    result=run_workflow(q,None,answer,{},classifier_factory=factory)
    assert result['answer']['status']=='insufficient_information' and result['classification'] is None
    factory.assert_not_called();answer.assert_not_called()


def test_unresolved_subject_is_not_used_to_generate_a_confident_chapter(monkeypatch):
    import classification
    monkeypatch.setattr(classification,'predict_subject_candidates',lambda *_:[('Physics',.55),('Chemistry',.40)])
    monkeypatch.setattr(classification,'DIFFICULTY_REVIEW',False)
    bundle=classification.ModelBundle(None,object(),None,None,SimpleNamespace(predict=lambda _:['Moderate']))
    client=Mock();client.generate.side_effect=OllamaError('offline')
    engine=classification.Classifier(bundle,client);engine.predict_chapter=Mock(side_effect=AssertionError('Wrong subject should not route'))
    info=engine.classify('A complete but ambiguous educational task.')
    assert info['subject']=='Physics' and info['chapter']=='Uncertain chapter'
    assert info['routing_uncertainty']['subject']
    fn=Mock(return_value={'status':'uncertain'})
    run_workflow('A complete but ambiguous educational task.',SimpleNamespace(classify=lambda _:info),fn,{})
    assert fn.call_args.args[1:3]==('General','Uncertain chapter')


def test_chapter_abstention_does_not_discard_resolved_subject():
    info=dict(subject='Biology',chapter='Unknown',difficulty='Moderate',visual_consistency=dict(status='needs_review',conflict_scope='chapter'))
    fn=Mock(return_value={'status':'ok'})
    run_workflow('An educational task.',SimpleNamespace(classify=lambda _:info),fn,{})
    assert fn.call_args.args[1:3]==('Biology','Uncertain chapter')


def test_ambiguous_multiple_visual_notice_explains_the_actual_conflict():
    result=visual_input_notice('Draw a Punnett square for Tt x Tt and plot y=x.')
    assert 'multiple visual families' in result['final_answer']


def test_invalid_local_reference_does_not_claim_a_model_correction(monkeypatch):
    import answer_generator
    monkeypatch.setattr(answer_generator,'parse_answer',Mock(side_effect=OllamaError('Invalid local payload')))
    client=Mock()
    with pytest.raises(OllamaError,match='no language-model answer was attempted'):
        generate_answer_result('Show Tt x Tt Punnett square.',client=client,prefer_local=True)
    client.generate.assert_not_called()


def test_visual_cache_is_bounded_and_payload_mutation_does_not_leak():
    from visual_learning.engine import _build_visual
    q='Draw two resistors of 5 ohm and 10 ohm in parallel across 20 V.'
    _build_visual.cache_clear();a=build_visual(q)
    a.spec.data['resistors'].append(500)
    b=build_visual(q)
    assert b.spec.data['resistors']==[5,10] and a==b
    assert _build_visual.cache_info().hits==1 and _build_visual.cache_info().maxsize==64
    assert build_visual([]).status=='unsupported'


def test_explicit_unrecognized_graph_bounds_are_not_silently_replaced():
    assert build_visual('Plot y=x with domain [0,1].').spec is None
    assert build_visual('Plot y=x from 2 to invalid.').spec is None
    assert build_visual('Plot y=x for x in [0,1].').spec.data['domain']==[0,1]


@pytest.mark.parametrize('q,key,bad',[
    ('Draw two resistors of 3 ohm and 6 ohm in series across 18 V.','total_current','2 mA'),
    ('Draw two resistors of 3 ohm and 6 ohm in series across 18 V.','voltage_drop_1','6 mV'),
    ('Visualize binary search for target=8 in [1,3,5,8,10].','search_result','Target 8 found at zero-based index 1.'),
    ('Visualize selection sort on [1e2,2e1,3] after every pass.','sorting_passes','Pass 1: [20,100,3]\nPass 2: [3,20,100]'),
])
def test_wrong_results_and_unit_prefixes_fail_visual_agreement(q,key,bad):
    contract=answer_contract(q,requested_outputs(q));draft=copy.deepcopy(contract.candidate);draft['outputs'][key]=bad
    assert not agreement_check(draft,contract)['valid']


def test_unsupported_current_source_is_not_drawn_as_voltage_source():
    assert build_visual('Draw two resistors of 6 ohm and 3 ohm in parallel with a 2 A current source.').spec is None


def test_reference_style_image_links_are_removed_but_citations_remain():
    text='![diagram][remote]\n[remote]: https://example.org/generated\n[source](https://example.org/reference)'
    cleaned=remove_model_images(text)
    assert '![' not in cleaned and '[source](https://example.org/reference)' in cleaned


def test_annotation_release_cache_signature_changes_on_input_edit(tmp_path):
    from annotation_data import release_signature
    for name in ('manifest.json','human_review_queue.csv','taxonomy.json'): (tmp_path/name).write_text('{}')
    before=release_signature(tmp_path);(tmp_path/'taxonomy.json').write_text('{"modified":true}')
    assert release_signature(tmp_path)!=before


def test_annotation_resource_cache_revalidates_changed_revision(monkeypatch,tmp_path):
    import annotation_dashboard as dashboard
    import streamlit as st
    st.cache_resource.clear()
    load=Mock(side_effect=[SimpleNamespace(fingerprint='old'),ValueError('Pinned file changed')])
    monkeypatch.setattr(dashboard,'load_release',load)
    monkeypatch.setattr(dashboard,'ReviewStore',lambda *_:object())
    dashboard.resources(str(tmp_path/'test.sqlite3'),('revision1',))
    dashboard.resources(str(tmp_path/'test.sqlite3'),('revision1',))
    assert load.call_count==1
    with pytest.raises(ValueError,match='Pinned file changed'):
        dashboard.resources(str(tmp_path/'test.sqlite3'),('revision2',))
    assert load.call_count==2
    st.cache_resource.clear()


@pytest.mark.parametrize('q',[
    'Show a Punnett square.','Draw a parallel resistor circuit.',
    'Calculate the acceleration of a body under a force.','Find the angle in [IMAGE].',
])
def test_student_app_clarifies_even_when_model_loader_is_unavailable(monkeypatch,q):
    import streamlit as st
    import classification
    from streamlit.testing.v1 import AppTest
    st.cache_data.clear();st.cache_resource.clear()
    loader=Mock(side_effect=FileNotFoundError('Weights unavailable'))
    monkeypatch.setattr(classification,'load_models',loader)
    app=AppTest.from_file(str(Path(__file__).resolve().parents[1]/'01_educational_models/src/unified_classifier_app.py')).run(timeout=30)
    app.text_area[0].input(q).run();app.button(key='submit_question').click().run(timeout=60)
    assert not app.exception and not app.error
    assert app.session_state['workflow_result']['answer']['status']=='insufficient_information'
    loader.assert_not_called()
    st.cache_data.clear();st.cache_resource.clear()


@pytest.mark.parametrize('name',[
    'linear','quadratic','intersection','trig','series','parallel','ohm','distance','velocity',
    'energy','stoich','periodic','punnett','dna','bubble','selection','search','flow',
])
def test_every_supported_visual_template_displays_and_downloads(monkeypatch,name):
    import streamlit as st
    import classification,answer_generator
    from streamlit.testing.v1 import AppTest
    from test_visual_learning import QUESTIONS
    st.cache_data.clear();st.cache_resource.clear()
    info=dict(subject='Mathematics',confidence=.9,chapter='Demonstration',difficulty='Moderate',chapter_method='test',difficulty_method='test',timings={},warnings=[])
    classifier=SimpleNamespace(classify=Mock(return_value=info))
    monkeypatch.setattr(classification,'load_models',lambda *_:object())
    monkeypatch.setattr(classification,'Classifier',lambda *_:classifier)
    value=parse_answer(json.dumps(dict(concept='Display fixture only.',steps=['The diagram is calculated from explicit input.'],final_answer='See the local visual for the supplied input.',uncertainty='The fixture is not a correctness claim.',status='ok')))
    generate=Mock(return_value=value)
    monkeypatch.setattr(answer_generator,'generate_answer_result',generate)
    q=QUESTIONS[name]
    app=AppTest.from_file(str(Path(__file__).resolve().parents[1]/'01_educational_models/src/unified_classifier_app.py')).run(timeout=30)
    app.text_area[0].input(q).run();app.button(key='submit_question').click().run(timeout=60)
    assert not app.exception and not app.error and len(app.image)==1
    assert len(app.get('download_button'))==2
    from visual_learning.rendering import render_visual,frame_count
    spec=build_visual(q).spec;rendered=render_visual(spec,frame_count(spec)-1)
    assert rendered.png.startswith(b'\x89PNG') and b'<svg' in rendered.svg
    if app.slider:
        app.slider[0].set_value(int(app.slider[0].max)).run(timeout=60)
        assert not app.exception and generate.call_count==1 and classifier.classify.call_count==1
    st.cache_data.clear();st.cache_resource.clear()


def test_student_app_model_load_failure_is_retryable(monkeypatch):
    import streamlit as st
    import classification,answer_generator
    from streamlit.testing.v1 import AppTest
    st.cache_data.clear();st.cache_resource.clear()
    loader=Mock(side_effect=[FileNotFoundError('Weights unavailable'),object()])
    info=dict(subject='Biology',confidence=.9,chapter='Photosynthesis in Higher Plants',difficulty='Moderate',chapter_method='test',difficulty_method='test',timings={},warnings=[])
    monkeypatch.setattr(classification,'load_models',loader)
    monkeypatch.setattr(classification,'Classifier',lambda *_:SimpleNamespace(classify=lambda _:info))
    generator=Mock(return_value=parse_answer(json.dumps(dict(concept='Photosynthesis',steps=['Light-dependent and carbon-fixation reactions.'],final_answer='Light energy supports carbon fixation.',uncertainty='Fixture only.',status='ok'))))
    monkeypatch.setattr(answer_generator,'generate_answer_result',generator)
    app=AppTest.from_file(str(Path(__file__).resolve().parents[1]/'01_educational_models/src/unified_classifier_app.py')).run(timeout=30)
    app.text_area[0].input('Explain photosynthesis.').run();app.button(key='submit_question').click().run(timeout=60)
    assert not app.exception and any('Weights unavailable' in e.value for e in app.error)
    assert not app.session_state['workflow_busy'] and not app.button(key='submit_question').disabled
    app.button(key='submit_question').click().run(timeout=60)
    assert not app.exception and not app.error and loader.call_count==2 and generator.call_count==1
    st.cache_data.clear();st.cache_resource.clear()


@pytest.mark.integration
@pytest.mark.skipif(os.getenv('ROBOVAANI_INTEGRATION')!='1',reason='Explicit local model test only')
def test_real_local_models_with_refused_ollama_connection():
    import socket
    from classification import Classifier,load_models
    from local_config import Settings
    from ollama_client import OllamaClient
    q='Draw two resistors of 6 ohm and 3 ohm in parallel across 12 V.'
    # A reserved port refuses requests without touching the user's Ollama.
    with socket.socket() as port:
        port.bind(('127.0.0.1',0))
        client=OllamaClient(Settings(ollama_url=f'http://127.0.0.1:{port.getsockname()[1]}'))
        engine=Classifier(load_models(),client=client)
        state={}
        result=run_workflow(q,engine,lambda *a:generate_answer_result(*a,client=client,prefer_local=True),state)
        assert not result['error'] and result['answer']['status']=='ok'
        assert result['answer']['verification']['status']=='passed_limited'
        assert 'fallback' in result['classification']['chapter_method']
        assert result['answer']['quality_repair']['generation_attempts']==0 and not state['workflow_busy']
