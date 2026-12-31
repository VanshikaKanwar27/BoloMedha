"""Exposed live-demo regressions; no evaluation labels or model fitting."""
import json
from collections import Counter
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import Mock

import pytest

from answer_generator import generate_answer_result
from answer_quality import parse_answer, normalize_uncertainty, remove_model_images
from ollama_client import OllamaError
from question_tasks import requested_outputs
from visual_learning import build_visual
from visual_learning.contracts import answer_contract, agreement_check, visual_input_notice
from visual_learning.consistency import review_consistency, check_chapter
from visual_learning.rendering import render_visual
from workflow import run_workflow

PHYSICS='Draw the parallel circuit of 6 Ω and 3 Ω resistors across a 12 V power supply.'
BIOLOGY='Show the Tt × Tt Punnett square.'
SORTING='Visualize bubble sort and move the sorting slider.'
CHEMISTRY='Show the reaction-energy diagram with supplied energy values.'
MATHS='Plot y=x^2-4 with roots and tangent at x=1.'
SORT_VALUES='Visualize bubble sort on [5, 2, 8, 1, 3] and show every pass.'
ENERGY_VALUES='Show a reaction-energy diagram with reactants=10 kJ/mol, products=-20 kJ/mol, transition state=50 kJ/mol.'


def generate(question,value=None,offline=False):
    client=Mock()
    if offline: client.generate.side_effect=OllamaError('offline')
    else: client.generate.return_value=json.dumps(value or dict(concept='Wrong draft',steps=['Guess the missing result.'],final_answer='Unknown',status='ok',uncertainty='None'))
    return generate_answer_result(question,client=client),client


@pytest.mark.parametrize('question',[
    SORTING,CHEMISTRY,'Draw bubble sort with a sorting slider.',
    'Show selection sort after every pass.', 'Visualise binary search.',
    'Draw the reaction energy profile.',
    'Show a reaction-energy diagram with reactants=10 kJ/mol and products=-20 kJ/mol.',
    'Visualize bubble sort on [5, nan, 1].',
])
def test_incomplete_visual_input_never_reaches_classifier_or_qwen(question):
    classifier=Mock(); generator=Mock(); state={}
    workflow=run_workflow(question,classifier,generator,state)
    classifier.classify.assert_not_called(); generator.assert_not_called()
    assert workflow['classification'] is None and workflow['answer']['status']=='insufficient_information'
    assert workflow['answer']['quality_repair']['generation_attempts']==0
    assert workflow['answer']['verification']['status']=='not_checked' and not state['workflow_busy']
    result,client=generate(question)
    client.generate.assert_not_called()
    assert result['preflight']['visual_inputs'] and not result.get('visual_reference')
    assert 'assumed' in result['final_answer']


@pytest.mark.parametrize('question',[
    SORT_VALUES,ENERGY_VALUES,PHYSICS,BIOLOGY,MATHS,
    'Explain bubble sort complexity.', 'Show bubble sort pseudocode.',
    'Draw a binary search flowchart.', 'Write code for selection sort.',
])
def test_complete_or_conceptual_questions_are_not_missing_input_gated(question):
    assert visual_input_notice(question) is None


@pytest.mark.parametrize('question',[PHYSICS,'Draw two resistors of 6 ohm and 3 ohm in parallel across 12 volts.'])
@pytest.mark.parametrize('mode',['wrong_law','declined','offline'])
def test_valid_parallel_drawing_uses_shared_facts_and_one_complete_repair(question,mode):
    draft=dict(concept='A current source with a voltage-divider rule.',steps=['Calculate the current.'],
               final_answer='Apply the voltage divider.',status='insufficient_information' if mode=='declined' else 'ok',uncertainty='None')
    result,client=generate(question,draft,offline=mode=='offline')
    assert client.generate.call_count==1 and result['quality_repair']['correction_attempts']==1
    assert result['quality_repair']['method']=='deterministic_reference' and result['status']=='ok'
    assert result['verification']['status']=='passed_limited'
    assert result['outputs']['equivalent_resistance']=='2 ohm'
    assert result['outputs']['total_current']=='6 A'
    assert result['outputs']['branch_current_1']=='2 A' and result['outputs']['branch_current_2']=='4 A'
    assert 'each have 12 V' in result['outputs']['branch_voltages']
    assert '12/6=2' in ' '.join(result['steps']) and '12/3=4' in ' '.join(result['steps'])
    assert 'voltage-divider' not in result['markdown'].lower() and 'current source' not in result['markdown'].lower()
    reference=result['visual_reference']; facts=reference['facts']
    assert facts['voltage_drops']==[12,12] and facts['currents']==[2,4]
    assert facts['edges']==[('A','B'),('A','B')]
    assert 'not certified' in result['uncertainty']


@pytest.mark.parametrize('question',[BIOLOGY,'Display a Punnett square for Aa x Aa.'])
def test_explicit_cross_has_complete_mutually_consistent_reference(question):
    result,client=generate(question)
    assert result['status']=='ok' and client.generate.call_count==1
    facts=result['visual_reference']['facts']
    assert facts['genotypes']==[.25,.5,.25] and facts['phenotypes']==[.75,.25]
    assert list(Counter(facts['cells']).values())==[1,2,1]
    assert '1:2:1' in result['final_answer'] and '3:1' in result['final_answer'] and '25%' in result['final_answer']
    assert result['task_verification']['checks']['monohybrid']['valid']


@pytest.mark.parametrize('decision',['Biology','Mathematics','offline'])
def test_high_confidence_conflict_requires_independent_review_and_preserves_raw_model(monkeypatch,decision):
    import classification
    candidates=[('Mathematics',.867),('Biology',.09),('Physics',.043)]
    monkeypatch.setattr(classification,'predict_subject_candidates',lambda *_:candidates)
    monkeypatch.setattr(classification,'DIFFICULTY_REVIEW',False)
    client=Mock()
    if decision=='offline': client.generate.side_effect=OllamaError('offline')
    else: client.generate.return_value=json.dumps(dict(subject=decision,reason='Independent subject judgment.'))
    models=classification.ModelBundle(None,object(),None,None,SimpleNamespace(predict=lambda _:['Moderate']))
    engine=classification.Classifier(models,client)
    engine.predict_chapter=Mock(return_value=('Principles of Inheritance and Variation','test',[]))
    info=engine.classify(BIOLOGY)
    assert info['raw_subject']=='Mathematics' and info['confidence']==.867 and info['subject_candidates']==candidates
    assert client.generate.call_count==1
    prompt=client.generate.call_args.args[0]
    assert 'validated punnett' not in prompt.lower() and 'forced' not in prompt.lower()
    if decision=='Biology':
        assert info['subject']=='Biology' and info['visual_consistency']['status']=='review_confirmed'
        engine.predict_chapter.assert_called_once_with(BIOLOGY,'Biology')
    else:
        assert info['subject']=='Mathematics' and info['visual_consistency']['status']=='needs_review'
        answer_fn=Mock(return_value={'status':'ok'})
        run_workflow(BIOLOGY,SimpleNamespace(classify=lambda _:info),answer_fn,{})
        assert answer_fn.call_args.args[1:3]==('General','Uncertain chapter')


def test_chapter_conflict_warns_without_taxonomy_override():
    consistency=dict(kind='punnett',status='matched')
    check_chapter(consistency,'Biology','Anatomy of Flowering Plants')
    assert consistency['status']=='needs_review'


@pytest.mark.parametrize('decision',['Principles of Inheritance and Variation','Molecular Basis of Inheritance','offline'])
def test_chapter_context_review_is_bounded_independent_and_can_abstain(decision):
    from visual_learning.consistency import review_chapter_consistency
    from routing_policy import curriculum_labels
    from chapter_taxonomy import CHAPTERS
    consistency=dict(kind='punnett',status='review_confirmed',review_subject='Biology')
    check_chapter(consistency,'Biology','Molecular Basis of Inheritance')
    client=Mock()
    if decision=='offline': client.chapter.side_effect=OllamaError('offline')
    else: client.chapter.return_value=decision
    labels=curriculum_labels('Biology',CHAPTERS['Biology'])
    chapter=review_chapter_consistency(BIOLOGY,consistency,'Biology','Molecular Basis of Inheritance',labels,client)
    client.chapter.assert_called_once()
    prompt,choices=client.chapter.call_args.args
    assert tuple(choices)==labels and len(choices)==24
    assert 'computed_combinations' in prompt and 'TT' in prompt and 'tt' in prompt
    if decision=='Principles of Inheritance and Variation':
        assert chapter==decision and consistency['status']=='review_confirmed'
    else:
        assert chapter=='Molecular Basis of Inheritance' and consistency['status']=='needs_review'
        assert consistency['conflict_scope']=='chapter'


@pytest.mark.parametrize('question,subject',[(BIOLOGY,'Biology'),(PHYSICS,'Physics'),(MATHS,'Physics'),('Draw a Tt x Aa Punnett square.','Mathematics')])
def test_agreement_cross_discipline_graph_or_invalid_spec_does_not_force_label(question,subject):
    client=Mock(); result=review_consistency(question,subject,client)
    assert result is None or result['status']=='matched'
    client.generate.assert_not_called()


def test_existing_confidence_trigger_unchanged():
    from routing_policy import review_trigger
    assert not review_trigger('top_two_margin',[('Mathematics',.867),('Biology',.09)])
    assert review_trigger('top_two_margin',[('Mathematics',.64),('Biology',.34)])
    assert review_trigger('legacy',[('Mathematics',.59),('Biology',.1)])


@pytest.mark.parametrize('question',[MATHS,'Graph y=x²-4 with roots and tangent at x=1.'])
def test_graph_answer_and_visual_preserve_roots_point_and_tangent(question):
    result,client=generate(question)
    assert client.generate.call_count==1 and result['status']=='ok'
    outputs=result['outputs']
    assert outputs['real_roots']=='-2, 2' and outputs['tangent_point']=='(1, -3)'
    assert result['visual_reference']['facts']['tangent']['slope']==2
    contract=answer_contract(question,requested_outputs(question))
    assert agreement_check(result,contract)['valid']
    from visual_learning.maths import X,parse_expression
    assert parse_expression(contract.facts['tangent']['expression'])==2*X-5
    assert 'None' not in result['markdown'] and 'not certified' in result['uncertainty']


@pytest.mark.parametrize('placeholder',['None',' none. ','null','N/A','Not applicable','No uncertainty'])
def test_uncertainty_placeholder_removed_at_parse_source(placeholder):
    value=dict(concept='Polynomial graph.',steps=['Use the supplied function.'],final_answer='Roots -2 and 2.',uncertainty=placeholder,status='ok')
    assert parse_answer(json.dumps(value))['uncertainty']==''
    assert normalize_uncertainty('None of the supplied observations establishes causality.').startswith('None of')


def test_external_latex_and_image_embeds_are_never_displayed():
    text='![energy](https://latex.codecogs.com/png.image?x) https://example.org/plot.svg <img src="https://example.org/a.png"> [source](https://example.org/reference)'
    cleaned=remove_model_images(text)
    assert 'codecogs' not in cleaned and 'plot.svg' not in cleaned and '<img' not in cleaned
    assert '[source](https://example.org/reference)' in cleaned
    value=dict(concept=text,steps=[text],final_answer=text,outputs={'answer':text},uncertainty=text,status='ok')
    answer=parse_answer(json.dumps(value))
    assert answer['presentation_safety']['issues'][0]['code']=='external_image'
    assert 'codecogs' not in answer['markdown']


@pytest.mark.parametrize('question',[SORT_VALUES,ENERGY_VALUES])
def test_provided_sorting_and_energy_share_actual_calculated_facts(question):
    result,client=generate(question)
    assert result['status']=='ok' and client.generate.call_count==1
    assert result['visual_validation']['valid']
    contract=answer_contract(question,requested_outputs(question))
    artifact=render_visual(contract.spec)
    assert artifact.png.startswith(b'\x89PNG\r\n\x1a\n') and b'<svg' in artifact.svg
    if question==SORT_VALUES:
        assert result['visual_reference']['facts']['states']==[[5,2,8,1,3],[2,5,1,3,8],[2,1,3,5,8],[1,2,3,5,8],[1,2,3,5,8]]
        assert all(f'Pass {i}:' in result['final_answer'] for i in range(1,5))
    else:
        assert result['visual_reference']['facts']==dict(delta_h=-30,activation_forward=40,activation_reverse=70)
        assert result['outputs']['delta_h']=='-30 kJ/mol' and result['outputs']['activation_forward']=='40 kJ/mol'
        assert 'codecogs' not in result['markdown']


@pytest.mark.parametrize('question,key,bad_unit',[
    (ENERGY_VALUES,'delta_h','-30 J/mol'),
    (ENERGY_VALUES,'activation_forward','40 J/mol'),
    (PHYSICS,'branch_voltages','R1 and R2 each have 12 mV.'),
])
def test_same_numbers_with_wrong_units_are_not_verified(question,key,bad_unit):
    contract=answer_contract(question,requested_outputs(question))
    value=dict(contract.candidate,outputs=dict(contract.candidate['outputs']))
    value['outputs'][key]=bad_unit
    assert not agreement_check(value,contract)['valid']
    result,client=generate(question,value)
    assert result['status']=='ok' and result['visual_validation']['valid']
    assert result['quality_repair']['correction_attempts']==1 and client.generate.call_count==1


@pytest.mark.parametrize('question',[
    'Draw a molecular structure of phenol.', 'Plot y=__import__("os").system("whoami").',
    'Draw a series and parallel circuit of 6 ohm and 3 ohm.',
    'Draw the reaction-energy diagram with reactants=10 kJ/mol, products=20 kJ/mol, transition state=5 kJ/mol.',
])
def test_unsupported_and_ambiguous_requests_do_not_gain_reference_solution(question):
    assert build_visual(question).spec is None
    assert answer_contract(question,requested_outputs(question)) is None


@pytest.mark.parametrize('question',[
    PHYSICS+' Also derive resistor power and explain temperature dependence.',
    BIOLOGY+' Explain genetic linkage.',
    SORT_VALUES+' Give the time complexity and Python code.',
])
def test_local_repair_does_not_claim_to_cover_additional_unsupported_tasks(question):
    assert answer_contract(question,requested_outputs(question)) is None


@pytest.fixture
def ui(monkeypatch):
    import streamlit as st
    import classification,answer_generator
    from streamlit.testing.v1 import AppTest
    st.cache_data.clear(); st.cache_resource.clear()
    classifier=Mock(); classifier.classify.return_value=dict(subject='Physics',confidence=.9,chapter='Current Electricity',difficulty='Easy',chapter_method='test',difficulty_method='test',timings={},warnings=[])
    value=dict(concept='The explicit inputs are usable.',steps=['The independent visual uses student input.'],final_answer='Review the stated inputs.',uncertainty='Meaningful uncertainty remains.',status='insufficient_information',math_validation={'incorrect':False})
    generator=Mock(return_value=value)
    monkeypatch.setattr(classification,'load_models',lambda *_:object())
    monkeypatch.setattr(classification,'Classifier',lambda *_:classifier)
    monkeypatch.setattr(answer_generator,'generate_answer_result',generator)
    app=AppTest.from_file(str(Path(__file__).resolve().parents[1]/'01_educational_models/src/unified_classifier_app.py')).run(timeout=30)
    yield app,classifier,generator
    st.cache_data.clear(); st.cache_resource.clear()


@pytest.mark.parametrize('question',[SORTING,CHEMISTRY])
def test_student_missing_input_notice_has_no_fabricated_answer_or_ui_error(ui,question):
    app,classifier,generator=ui
    app.text_area[0].input(question).run(); app.button(key='submit_question').click().run(timeout=60)
    classifier.classify.assert_not_called(); generator.assert_not_called()
    assert not app.exception and not app.error and not app.image
    assert any('Please supply' in m.value for m in app.markdown)
    assert any('Visual unavailable' in m.value for m in app.info)


def test_valid_visual_survives_answer_decline(ui):
    app,_,_=ui
    app.text_area[0].input(PHYSICS).run(); app.button(key='submit_question').click().run(timeout=60)
    assert not app.exception and len(app.image)==1 and len(app.get('download_button'))==2
    assert any('declined request' in w.value for w in app.warning)
    assert any('Meaningful uncertainty remains' in w.value for w in app.warning)


def test_supplied_sorting_slider_works_without_reclassifying_or_generating(ui):
    app,classifier,generator=ui
    app.text_area[0].input(SORT_VALUES).run(); app.button(key='submit_question').click().run(timeout=60)
    app.slider[0].set_value(4).run(timeout=60)
    assert app.slider[0].value==4 and len(app.image)==1 and not app.exception
    assert classifier.classify.call_count==1 and generator.call_count==1


def test_conflicting_route_abstains_in_student_display(ui):
    app,classifier,_=ui
    classifier.classify.return_value.update(subject='Mathematics',raw_subject='Mathematics',chapter='Circles',visual_consistency=dict(status='needs_review',reason='The task conflicts with the route.'))
    app.text_area[0].input(BIOLOGY).run(); app.button(key='submit_question').click().run(timeout=60)
    assert not app.exception
    developer=next(e for e in app.expander if e.label=='Developer details')
    assert not developer.proto.expanded
    assert next(m.value for m in developer.metric if m.label=='Subject')=='Needs review'
    assert any('**Chapter:** Needs review' in m.value for m in developer.markdown)
    assert len(app.image)==1


def test_chapter_only_conflict_keeps_reviewed_biology_visible(ui):
    app,classifier,_=ui
    classifier.classify.return_value.update(subject='Biology',raw_subject='Mathematics',subject_method='DistilBERT + validated-task consistency Qwen review',
        chapter='Molecular Basis of Inheritance',visual_consistency=dict(status='needs_review',conflict_scope='chapter',reason='The chapter needs review.'))
    app.text_area[0].input(BIOLOGY).run(); app.button(key='submit_question').click().run(timeout=60)
    assert not app.exception
    developer=next(e for e in app.expander if e.label=='Developer details')
    assert not developer.proto.expanded
    assert next(m.value for m in developer.metric if m.label=='Subject')=='Biology'
    assert any('**Chapter:** Needs review' in m.value for m in developer.markdown)
