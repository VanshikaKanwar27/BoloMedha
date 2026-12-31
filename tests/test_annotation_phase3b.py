"""Synthetic review identities/labels exist only in temporary test databases."""
import copy
import json
import sqlite3
from pathlib import Path

import pytest

from annotation_data import (HARD_FLAGS,ReleaseData,SUBJECTS,json_text,load_release,make_pilot,validate_boundaries)
from annotation_store import ReviewError,ReviewStore
from training_baseline import (TrainingConfig,expected_labels,fit_baseline,select_candidates,
                               run_experiment,validate_training_data)


@pytest.fixture(scope='module')
def real_data():
    return load_release()


@pytest.fixture
def data(real_data):
    source = copy.deepcopy(next(r for r in real_data.records.values()
        if r['proposed_role']=='train_pending_review' and r['subject']=='Biology' and not HARD_FLAGS.intersection(r['quality_flags'])))
    rows = {}
    for index,role in enumerate(['train_pending_review','validation_pending_review','protected_legacy_evaluation']):
        row = copy.deepcopy(source)
        row.update(question_id=f'synthetic_{index}',question=f'Synthetic review fixture {index}; never actual gold data.',
            proposed_role=role,family_group_id=f'family_{index}',leakage_group_id=f'leak_{index}',
            quality_flags=['missing_or_conflicted_difficulty','source_paper_unknown'],source_papers=[],
            protected_reasons=['old_test'] if index==2 else [],prior_training_exposure=False)
        rows[row['question_id']] = row
    return ReleaseData(rows,real_data.taxonomy,'synthetic_test_fingerprint','test_only')


@pytest.fixture
def store(tmp_path,data):
    result = ReviewStore(tmp_path/'review.sqlite3',data)
    for name in ('r1','r2','judge'):
        result.register(name,name,['Biology'],'Synthetic unit-test profile',True)
    return result


@pytest.fixture
def vote():
    return dict(subject='Biology',**{'class':'12'},chapter_id='ncert.bio.12.04',difficulty='Easy',
        complete=True,rationale='Synthetic rationale for fixture only',completeness_notes='Synthetic completeness',
        reference='Synthetic fixture reference',rights_evidence='Synthetic test author',
        paper_id='fixture_paper_train',paper_evidence='Synthetic paper evidence',paper_verified=True,
        exam_type='',exam_evidence='',resolved_flags={})


def submit_pair(store,vote,key='synthetic_0'):
    a = store.act(key,'r1','submit',vote,store.snapshot(key)['revision'])
    b = store.act(key,'r2','submit',vote,a['revision'])
    return [e['seq'] for e in store._latest(b['history'])]


def approval(vote,event_ids):
    return dict(vote,review_event_ids=event_ids,adjudication_reason='Synthetic explicit adjudication')


def test_draft_persists_after_reopen_database(store,data):
    first = store.act('synthetic_0','r1','draft',{'note':'partial draft'},0)
    reopened = ReviewStore(store.path,data).snapshot('synthetic_0')
    assert reopened == first
    assert first['state']=='draft' and first['history'][0]['created_at'].endswith('+00:00')


def test_history_is_append_only_and_records_identity(store):
    store.act('synthetic_0','r1','draft',{},0)
    store.act('synthetic_0','r1','draft',{'changed':True},1)
    history = store.snapshot('synthetic_0')['history']
    assert [e['revision'] for e in history]==[1,2]
    assert all(e['actor']=='r1' for e in history)
    with pytest.raises(sqlite3.IntegrityError,match='append-only'):
        with store.connect() as db: db.execute('DELETE FROM events')


def test_stale_session_cannot_overwrite_new_vote(store):
    store.act('synthetic_0','r1','draft',{},0)
    with pytest.raises(ReviewError,match='another session'):
        store.act('synthetic_0','r2','draft',{},0)
    assert len(store.snapshot('synthetic_0')['history'])==1


def test_release_fingerprint_binding(store,data):
    changed = copy.deepcopy(data)
    changed.fingerprint='different_release'
    with pytest.raises(ReviewError,match='different pinned release'):
        ReviewStore(store.path,changed)


def test_pinned_queue_rejects_content_change(real_data,tmp_path):
    from annotation_data import RELEASE
    manifest = json.loads((RELEASE/'manifest.json').read_text())
    (tmp_path/'manifest.json').write_text(json.dumps(manifest))
    (tmp_path/'human_review_queue.csv').write_text('tampered question labels')
    with pytest.raises(ValueError,match='Pinned Phase 3A file changed'):
        load_release(tmp_path)


@pytest.mark.parametrize('field,value',[
    ('subject','Physics'),('class','11'),('chapter_id','invented'),('difficulty','Expert'),('complete','yes')])
def test_taxonomy_and_required_labels_checked(store,vote,field,value):
    with pytest.raises(ReviewError): store.act('synthetic_0','r1','submit',dict(vote,**{field:value}),0)


def test_non_educator_and_wrong_expertise_cannot_submit(store,vote):
    store.register('observer','observer',['Biology'],'Observer',False)
    with pytest.raises(ReviewError,match='educator expertise'):
        store.act('synthetic_0','observer','submit',vote,0)
    store.register('phys_teacher','teacher',['Physics'],'Physics teacher',True)
    with pytest.raises(ReviewError,match='educator expertise'):
        store.act('synthetic_0','phys_teacher','submit',vote,0)


def test_duplicate_identity_profile_cannot_be_overwritten(store):
    with pytest.raises(ReviewError,match='different profile'):
        store.register('R1','Someone else',['Biology'],'different',True)


def test_protected_evaluation_is_read_only(store,vote):
    for action in ('draft','submit','approve','reopen'):
        with pytest.raises(ReviewError,match='Protected legacy evaluation'):
            store.act('synthetic_2','r1',action,vote,0)
    assert store.approved_records()==[]


def test_disagreement_requires_adjudication(store,vote):
    store.act('synthetic_0','r1','submit',vote,0)
    result = store.act('synthetic_0','r2','submit',dict(vote,difficulty='Tough'),1)
    assert result['state']=='needs-adjudication'
    assert store.approved_records()==[]


def test_context_triage_can_request_adjudication_without_guessing_a_label(store):
    result = store.act('synthetic_0','r1','flag',{'reason':'No supported class/chapter; source recovery required.'},0)
    assert result['state']=='needs-adjudication' and store.approved_records()==[]


def test_two_reviewers_still_require_explicit_separate_adjudicator(store,vote):
    ids = submit_pair(store,vote)
    assert store.snapshot('synthetic_0')['state']=='submitted'
    assert store.approved_records()==[]
    with pytest.raises(ReviewError,match='separate adjudicator'):
        store.act('synthetic_0','r1','approve',approval(vote,ids),2)


def test_single_review_ai_or_source_labels_cannot_approve(store,vote):
    result = store.act('synthetic_0','r1','submit',vote,0)
    ids = [result['history'][0]['seq']]
    with pytest.raises(ReviewError,match='exactly two'):
        store.act('synthetic_0','judge','approve',approval(vote,ids),1)


@pytest.mark.parametrize('field,value',[
    ('complete',False),('rights_evidence',''),('paper_id',''),('paper_evidence',''),('paper_verified',False),
    ('reference',''),('rationale',''),('adjudication_reason','')])
def test_approval_evidence_is_mandatory(store,vote,field,value):
    ids = submit_pair(store,vote)
    with pytest.raises(ReviewError):
        store.act('synthetic_0','judge','approve',dict(approval(vote,ids),**{field:value}),2)


def test_exam_tags_require_evidence(store,vote):
    ids = submit_pair(store,vote)
    with pytest.raises(ReviewError,match='exam evidence'):
        store.act('synthetic_0','judge','approve',dict(approval(vote,ids),exam_type='NEET'),2)


def test_missing_media_cannot_be_checked_away(store,vote,data,tmp_path):
    data.records['synthetic_0']['quality_flags'].append('unresolved_image_placeholder')
    ids = submit_pair(store,vote)
    with pytest.raises(ReviewError,match='Recover missing context'):
        store.act('synthetic_0','judge','approve',approval(vote,ids),2)


def test_standalone_missing_options_requires_each_educator_to_resolve_warning(store,vote,data):
    data.records['synthetic_0']['quality_flags'].append('source_options_not_preserved')
    ids = submit_pair(store,vote)
    with pytest.raises(ReviewError,match='Resolve every outstanding'):
        store.act('synthetic_0','judge','approve',approval(vote,ids),2)
    resolved = dict(vote,resolved_flags={'source_options_not_preserved':'Synthetic fixture is standalone; independently checked the reference solution.'})
    # New independently submitted resolutions, with an explicit adjudicator too.
    ids = submit_pair(store,resolved)
    store.act('synthetic_0','judge','approve',approval(resolved,ids),4)
    assert len(store.approved_records())==1


def test_gold_export_has_only_approvals_and_preserves_split(store,vote,tmp_path):
    ids = submit_pair(store,vote)
    store.act('synthetic_0','judge','approve',approval(vote,ids),2)
    rows = store.export_gold(tmp_path/'export')
    assert len(rows)==1 and rows[0]['gold'] is True
    assert rows[0]['verification_status']=='educator_verified'
    assert rows[0]['proposed_role']=='train_pending_review'
    assert len(rows[0]['source_review_events'])==2 and len(rows[0]['educator_declarations'])==3
    assert (tmp_path/'export/validation.jsonl').read_text()==''
    assert (tmp_path/'export/test.jsonl').read_text()==''
    with pytest.raises(FileExistsError): store.export_gold(tmp_path/'export')


def test_empty_gold_export_does_not_invent_labels(store,tmp_path):
    assert store.export_gold(tmp_path/'empty')==[]
    assert json.loads((tmp_path/'empty/manifest.json').read_text())['rows']==0


def test_drafting_again_invalidates_that_review_for_approval(store,vote):
    ids = submit_pair(store,vote)
    store.act('synthetic_0','r1','draft',vote,2)
    with pytest.raises(ReviewError,match='current independent'):
        store.act('synthetic_0','judge','approve',approval(vote,ids),3)


def test_approved_records_must_reopen_and_old_reviews_cannot_be_recycled(store,vote):
    ids = submit_pair(store,vote)
    store.act('synthetic_0','judge','approve',approval(vote,ids),2)
    with pytest.raises(ReviewError,match='reopen'):
        store.act('synthetic_0','r1','draft',vote,3)
    store.act('synthetic_0','judge','reopen',{'reason':'Evidence changed'},3)
    assert store.approved_records()==[]
    with pytest.raises(ReviewError,match='current independent'):
        store.act('synthetic_0','judge','approve',approval(vote,ids),4)


def test_new_authenticated_paper_cannot_cross_roles(store,vote):
    ids = submit_pair(store,vote)
    store.act('synthetic_0','judge','approve',approval(vote,ids),2)
    second_ids = submit_pair(store,vote,'synthetic_1')
    with pytest.raises(ReviewError,match='cross split'):
        store.act('synthetic_1','judge','approve',approval(vote,second_ids),2)


def test_known_protected_paper_cannot_be_reintroduced(store,vote,data):
    data.records['synthetic_2']['source_papers']=['fixture_paper_train']
    ids = submit_pair(store,vote)
    with pytest.raises(ReviewError,match='protected/different split'):
        store.act('synthetic_0','judge','approve',approval(vote,ids),2)


def test_pilot_is_repeatable_diverse_and_reports_real_shortages(real_data):
    a,summary = make_pilot(real_data)
    b,other = make_pilot(real_data)
    assert summary==other and [r['question_id'] for r in a]==[r['question_id'] for r in b]
    assert len(a)==38 and summary['by_subject']=={'Biology':30,'Chemistry':2,'Computer Science':1,'Mathematics':2,'Physics':3}
    assert sum(summary['shortages'].values())==112
    assert len({r['family_group_id'] for r in a})==len(a)
    assert all(r['proposed_role']=='train_pending_review' and not r['protected_reasons'] for r in a)
    assert all(not HARD_FLAGS.intersection(r['quality_flags']) for r in a)


@pytest.mark.parametrize('field', ['family_group_id','leakage_group_id','source_papers'])
def test_family_paper_leakage_detection(data,field):
    rows = list(copy.deepcopy(data.records).values())[:2]
    rows[1][field] = rows[0][field] if field!='source_papers' else ['paper1']
    if field=='source_papers': rows[0][field]=['paper1']
    with pytest.raises(ValueError,match='crosses split'): validate_boundaries(rows)


def test_training_gold_gate_empty_and_provisional_gate_single_subject(real_data,tmp_path):
    store = ReviewStore(tmp_path/'real_empty.sqlite3',real_data)
    gold,_ = select_candidates(real_data,TrainingConfig(),store)
    assert gold==[] and not validate_training_data(gold,TrainingConfig(),real_data)['allowed']
    cfg = TrainingConfig(label_mode='provisional')
    rows,_ = select_candidates(real_data,cfg,store)
    result = validate_training_data(rows,cfg,real_data)
    assert not result['allowed'] and result['train_distribution']=={'Biology':442}
    assert 'validation_paper_independence_unverified' in result['errors']


def test_training_validation_rejects_protected_modified_and_duplicate_rows(data):
    cfg = TrainingConfig(label_mode='provisional')
    rows = list(copy.deepcopy(data.records).values())
    rows[0]['question']='Changed source content'
    rows.append(copy.deepcopy(rows[0]))
    result = validate_training_data(rows,cfg,data)
    assert {'duplicate_question_id','source_content_or_split_modified:question','protected_or_test_record'} <= set(result['errors'])


def test_blocked_experiment_writes_evidence_without_fitting(store,data,tmp_path,monkeypatch):
    import training_baseline
    monkeypatch.setattr(training_baseline,'REPORT',tmp_path)
    monkeypatch.setattr(training_baseline,'fit_baseline',lambda *a:pytest.fail('Blocked data must never reach fit.'))
    output = tmp_path/'experiments/blocked'
    result = run_experiment(data,store,TrainingConfig(),output)
    assert result['status']=='blocked' and not (output/'baseline.joblib').exists()
    assert (output/'selected_inputs.jsonl').is_file()
    with pytest.raises(ValueError,match='No overwrites'):
        run_experiment(data,store,TrainingConfig(),output)


def test_training_output_cannot_target_production(store,data,tmp_path):
    with pytest.raises(ValueError,match='separate Phase 3B'):
        run_experiment(data,store,TrainingConfig(),tmp_path/'pretend_production_models')


def test_reproducible_training_configuration_and_synthetic_estimator_fit():
    # This trains only throwaway synthetic examples to test the implementation;
    # it is not a corpus baseline, educator annotation or deployable artifact.
    cfg = TrainingConfig(label_mode='provisional')
    assert json_text(cfg.__dict__)==json_text(TrainingConfig(label_mode='provisional').__dict__)
    train = [dict(question=f'Synthetic {subject} topic token {i}',subject=subject) for subject in SUBJECTS for i in range(3)]
    validation = [dict(question=f'Synthetic {subject} topic held',subject=subject) for subject in SUBJECTS]
    a,metrics_a = fit_baseline(train,validation,cfg)
    b,metrics_b = fit_baseline(train,validation,cfg)
    assert metrics_a==metrics_b
    assert (a[-1].coef_==b[-1].coef_).all()
    assert 'independent accuracy' in metrics_a['interpretation']
    assert 'held' not in a[0].vocabulary_  # features fit on train only


@pytest.mark.parametrize('kwargs', [dict(task='invalid'),dict(task='chapter'),dict(seed=True),dict(C=float('nan')),dict(min_df=0),dict(label_mode='auto')])
def test_invalid_training_config_rejected(kwargs):
    with pytest.raises(ValueError): TrainingConfig(**kwargs)


def test_annotation_dashboard_renders_and_saves_draft(tmp_path,monkeypatch):
    from streamlit.testing.v1 import AppTest
    path = tmp_path/'ui.sqlite3'
    monkeypatch.setenv('ROBOVAANI_ANNOTATION_DB',str(path))
    app_path = Path(__file__).resolve().parents[1]/'01_educational_models/src/annotation_dashboard.py'
    app = AppTest.from_file(str(app_path)).run(timeout=30)
    assert not app.exception
    app.text_input(key='reviewer_id').input('ui_reviewer')
    app.text_input(key='reviewer_name').input('Synthetic UI reviewer')
    app.text_input(key='qualifications').input('Test fixture only')
    app.multiselect(key='expertise').select('Biology')
    app.button(key='register_reviewer').click().run(timeout=30)
    assert not app.exception
    key = next(v for v in app.selectbox if v.label=='Question').value
    next(b for b in app.button if b.label=='Save draft').click().run(timeout=30)
    assert not app.exception
    data = load_release()
    reopened = ReviewStore(path,data).snapshot(key)
    assert reopened['history'][-1]['action']=='draft'
    assert reopened['history'][-1]['actor']=='ui_reviewer'
