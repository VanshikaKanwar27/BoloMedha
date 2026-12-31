"""Synthetic estimator tests are not educational training or gold evidence."""
import copy
import json
from pathlib import Path
from unittest.mock import Mock

import pytest

from annotation_data import REPORT, SUBJECTS, digest, load_release
from annotation_store import ReviewStore
from answer_generator import generate_answer_result
from phase6_evaluation import ANSWER_CASES, assess_answer, wilson_interval, independent_gas_equilibrium
import phase6_experiments as experiments
from training_baseline import TrainingConfig, validate_training_data


def test_organic_evaluation_cases_cover_supported_and_unsupported_requests():
    assert {'ethanol_structure','ethanol_dehydration','unsupported_organic'} <= ANSWER_CASES.keys()
    from visual_learning import build_visual
    assert build_visual(ANSWER_CASES['ethanol_structure'][2]).spec is not None
    assert build_visual(ANSWER_CASES['ethanol_dehydration'][2]).spec is not None
    assert build_visual(ANSWER_CASES['unsupported_organic'][2]).spec is None


@pytest.fixture(scope='module')
def release():
    return load_release()


def test_read_only_approval_adapter_preserves_database_and_release_binding(tmp_path,release):
    path=tmp_path/'review.sqlite3'
    ReviewStore(path,release)
    before=digest(path)
    reader=experiments.ReadOnlyReviews(path,release)
    assert reader.approved_records()==[] and digest(path)==before
    with pytest.raises(Exception,match='readonly'):
        with reader.connect() as db:
            db.execute("DELETE FROM metadata")
    altered=copy.copy(release);altered.fingerprint='wrong'
    with pytest.raises(ValueError,match='different pinned release'):
        experiments.ReadOnlyReviews(path,altered)


def test_missing_review_database_is_not_silently_created(tmp_path,release):
    path=tmp_path/'absent.sqlite3'
    with pytest.raises(Exception): experiments.ReadOnlyReviews(path,release)
    assert not path.exists()


@pytest.mark.parametrize('config',[TrainingConfig(),TrainingConfig(label_mode='provisional'),
    TrainingConfig(task='difficulty',label_mode='provisional'),
    *[TrainingConfig(task='chapter',subject=s,label_mode='provisional') for s in SUBJECTS]])
def test_actual_data_gates_block_before_any_estimator_creation(config,release,tmp_path,monkeypatch):
    monkeypatch.setattr(experiments,'EXPERIMENTS',tmp_path)
    monkeypatch.setattr(experiments,'candidate_pipeline',lambda *a:pytest.fail('Ineligible corpus must not fit.'))
    path=tmp_path/'blocked'
    result=experiments.compare_candidates(release,None,config,path)
    assert result['status']=='blocked' and not result['checks']['allowed']
    assert result['automatic_promotion'] is False
    assert result['candidates']==[] and not list(path.glob('*.joblib'))
    assert json.loads((path/'results.json').read_text())['status']=='blocked'


def test_output_is_new_and_separate_from_active_models(tmp_path,monkeypatch):
    monkeypatch.setattr(experiments,'EXPERIMENTS',tmp_path/'allowed')
    with pytest.raises(ValueError,match='new subdirectory'):
        experiments.experiment_directory(tmp_path/'pretend_active_models')
    with pytest.raises(ValueError): experiments.experiment_directory(tmp_path/'allowed')
    output=tmp_path/'allowed/run'
    experiments.experiment_directory(output)
    with pytest.raises(FileExistsError): experiments.experiment_directory(output)


@pytest.mark.parametrize('name',experiments.ALTERNATIVES)
def test_candidates_fit_train_only_and_have_reproducible_labels(name):
    config=TrainingConfig()
    # Deliberately small synthetic tokens, not corpus questions.
    texts=[f'synthetic topic {subject} token {i}' for subject in SUBJECTS for i in range(3)]
    truth=[s for s in SUBJECTS for _ in range(3)]
    a=experiments.candidate_pipeline(name,config).fit(texts,truth)
    b=experiments.candidate_pipeline(name,config).fit(texts,truth)
    validation=['neverobservedqzx validation sentinel']
    assert a.predict(validation).tolist()==b.predict(validation).tolist()
    assert list(a.classes_)==sorted(SUBJECTS)
    assert 'neverobservedqzx' not in a['tfidf'].vocabulary_
    assert a['classifier'].class_weight=='balanced'


def test_family_split_violation_and_protected_rows_still_rejected(release):
    rows=list(copy.deepcopy(release.records).values())[:2]
    rows[1]['question_id']=rows[0]['question_id']
    checks=validate_training_data(rows,TrainingConfig(),release)
    assert not checks['allowed'] and 'duplicate_question_id' in checks['errors']


@pytest.mark.parametrize('key',['math','parallel','genetics','sorting'])
def test_evaluator_accepts_supported_reference_without_claiming_full_correctness(key):
    subject,chapter,q=ANSWER_CASES[key]
    client=Mock()
    answer=generate_answer_result(q,subject,chapter,client=client,prefer_local=True)
    checked=assess_answer(q,answer)
    assert answer['status']=='ok',answer.get('verification')
    assert not checked['automated_checks_failed'],checked['detected_issues']
    assert checked['full_reasoning_correctness']=='not_assessed'
    assert checked['educator_reviewed'] is False
    client.generate.assert_not_called()


def test_raw_genetics_error_is_not_hidden_by_final_repair_status():
    subject,chapter,q=ANSWER_CASES['genetics']
    draft=generate_answer_result(q,subject,chapter,client=Mock(),prefer_local=True)
    draft['final_answer']=draft['final_answer'].replace('25%','50%')
    draft['verification']={'status':'passed_limited'}
    draft['outputs']['recessive_probability']='Short offspring: 50%.'
    checked=assess_answer(q,draft)
    assert checked['automated_checks_failed']
    assert checked['claimed_verification']['status']=='passed_limited'


@pytest.mark.parametrize('key',['missing_sort','missing_energy'])
def test_missing_input_failure_is_scored_independently(key):
    _,_,q=ANSWER_CASES[key]
    good=generate_answer_result(q,client=Mock(),prefer_local=True)
    assert assess_answer(q,good)['missing_input_behavior']=='passed'
    bad=dict(good,status='ok',final_answer='Invented 100 kJ/mol or [3,2,1].')
    assert assess_answer(q,bad)['missing_input_behavior']=='failed'


def test_wrong_intermediate_arithmetic_is_detected_even_with_correct_final():
    s,c,q=ANSWER_CASES['parallel']
    answer=generate_answer_result(q,s,c,client=Mock(),prefer_local=True)
    answer['steps'].append('Arithmetic: 6 + 3 = 12.')
    result=assess_answer(q,answer)
    assert result['automated_checks_failed']
    assert result['checks']['explicit_arithmetic']['incorrect']


def test_descriptive_interval_is_bounded_and_contains_agreement():
    low,high=wilson_interval(159,173)
    assert 0<low<159/173<high<1


@pytest.mark.parametrize('reaction,verb,claim,valid',[
    ('N2(g) + 3H2(g) ⇌ 2NH3(g)','increasing pressure','The equilibrium position does not shift.',False),
    ('2NO2(g) ⇌ N2O4(g)','compressing','The equilibrium position remains unchanged.',False),
    ('2NO2(g) ⇌ N2O4(g)','compressing','The equilibrium shifts to products.',True),
    ('2NO2(g) ⇌ N2O4(g)','expanding','The equilibrium shifts to reactants.',True),
    ('H2(g) + I2(g) ⇌ 2HI(g)','compressing','The equilibrium position does not shift.',True),
])
def test_independent_equilibrium_diagnostic_catches_no_shift_contradiction(reaction,verb,claim,valid):
    question=f'At constant temperature, explain equilibrium for {reaction} when {verb}.'
    answer=dict(concept='',steps=[],final_answer=claim)
    result=independent_gas_equilibrium(question,answer)
    assert result['checked'] and result['valid']==valid,result


@pytest.mark.parametrize('q',[
    'At constant temperature, increase inert gas pressure for N2(g) + 3H2(g) ⇌ 2NH3(g) equilibrium.',
    'At constant temperature, increase pressure for N2 + 3H2 ⇌ 2NH3 equilibrium.',
    'At constant temperature, increase pressure for N2(g) + H2(g) ⇌ NH3(g) equilibrium.',
])
def test_equilibrium_diagnostic_abstains_for_missing_conditions_and_invalid_reactions(q):
    assert not independent_gas_equilibrium(q,dict(final_answer='No shift.'))['checked']
