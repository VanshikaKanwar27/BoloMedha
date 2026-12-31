import json
from unittest.mock import Mock

import pytest

from chapter_taxonomy import CHAPTERS, DESCRIPTIONS
from ollama_client import OllamaError
from routing_policy import (GENETICS_CHAPTERS, curriculum_labels, descriptions,
                            legacy_parent, review_curriculum_chapter,
                            review_subject_candidates, review_trigger)


def test_curriculum_children_do_not_mutate_legacy_gold_or_checkpoint_names():
    before = list(CHAPTERS['Biology'])
    labels = curriculum_labels('Biology', before)
    assert len(labels) == 24 and len(set(labels)) == 24
    assert 'Genetics and Evolution' not in labels
    assert set(GENETICS_CHAPTERS) <= set(labels)
    assert CHAPTERS['Biology'] == before
    assert 'Genetics and Evolution' in CHAPTERS['Biology']
    for subject in ('Chemistry', 'Computer Science'):
        assert curriculum_labels(subject, CHAPTERS[subject]) == tuple(CHAPTERS[subject])
    for subject in ('Mathematics', 'Physics'):
        assert curriculum_labels(subject, DESCRIPTIONS[subject]) == tuple(DESCRIPTIONS[subject])


def test_parent_mapping_is_only_for_historical_biology_gold_comparison():
    for label in GENETICS_CHAPTERS:
        assert legacy_parent('Biology', label) == 'Genetics and Evolution'
        assert legacy_parent('Physics', label) == label
    assert legacy_parent('Physics', 'Work Power & Energy') == 'Work Power & Energy'
    assert legacy_parent('Biology', 'Biomolecules') == 'Biomolecules'


@pytest.mark.parametrize('policy', ['legacy', 'threshold_080', 'top_two_margin', 'compatibility'])
def test_high_confidence_prediction_is_not_blindly_overridden(policy):
    assert not review_trigger(policy, [('Physics', .95), ('Chemistry', .04)])


def test_predeclared_threshold_and_margin_policies_are_distinct():
    candidates = [('Physics', .7), ('Chemistry', .1)]
    assert review_trigger('threshold_080', candidates)
    assert not review_trigger('top_two_margin', candidates)
    candidates = [('Physics', .64), ('Chemistry', .34)]
    assert review_trigger('top_two_margin', candidates)
    assert not review_trigger('legacy', candidates)
    assert not review_trigger('legacy', [('Physics', .60), ('Chemistry', .40)])
    assert not review_trigger('legacy', [])


def test_candidate_review_rejects_third_subject_and_preserves_uncertainty():
    client = Mock()
    choices = [('Physics', .55), ('Chemistry', .4), ('Biology', .05)]
    client.generate.return_value = json.dumps({'reason': 'unclear', 'subject': 'Biology'})
    with pytest.raises(OllamaError):
        review_subject_candidates('A question', choices, client)
    client.generate.return_value = json.dumps({'reason': 'Neither is sufficient.', 'subject': 'Uncertain subject'})
    assert review_subject_candidates('A question', choices, client)['subject'] == 'Uncertain subject'
    schema = client.generate.call_args.kwargs['schema']
    assert schema['properties']['subject']['enum'] == ['Physics', 'Chemistry', 'Uncertain subject']


def test_compatibility_review_contains_both_taxonomies_not_an_answer_override():
    client = Mock()
    client.generate.return_value = json.dumps({'reason': 'Chemical reaction potential.', 'subject': 'Chemistry'})
    review_subject_candidates('A question', [('Physics', .55), ('Chemistry', .4)], client,
                              chapter_lists={'Physics': ['Current Electricity'], 'Chemistry': ['Electrochemistry']})
    prompt = client.generate.call_args.args[0]
    assert 'Current Electricity' in prompt and 'Electrochemistry' in prompt
    assert 'a missing chapter is not evidence against a discipline' in prompt


def test_full_taxonomy_includes_inheritance_and_molecular_biology_definitions():
    client = Mock()
    client.chapter.return_value = 'Molecular Basis of Inheritance'
    labels = curriculum_labels('Biology', CHAPTERS['Biology'])
    assert review_curriculum_chapter('Compare replication and transcription.', 'Biology', labels, client) == 'Molecular Basis of Inheritance'
    prompt, choices = client.chapter.call_args.args
    assert len(choices) == 24
    assert 'transcription to RNA' in prompt and 'Mendelian inheritance' in prompt
    assert 'Genetics and Evolution' not in choices
    assert set(choices) <= set(descriptions('Biology'))


def test_expanded_shortlist_remains_bounded():
    client = Mock()
    client.chapter.return_value = 'Electrochemistry'
    retriever = Mock()
    retriever.rank.return_value = [(label, .1) for label in CHAPTERS['Chemistry']]
    review_curriculum_chapter('A question', 'Chemistry', CHAPTERS['Chemistry'], client, size=8, retriever=retriever)
    assert len(client.chapter.call_args.args[1]) == 8


def engine_with_subjects(monkeypatch, candidates, client):
    import classification
    from types import SimpleNamespace
    monkeypatch.setattr(classification, 'predict_subject_candidates', lambda *_: candidates)
    monkeypatch.setattr(classification, 'DIFFICULTY_REVIEW', False)
    bundle = classification.ModelBundle(None, object(), None, None,
                                        SimpleNamespace(predict=lambda _: ['Moderate']))
    engine = classification.Classifier(bundle, client, subject_policy='top_two_margin', chapter_policies={})
    engine.predict_chapter = Mock(return_value=('Electrochemistry', 'test chapter', []))
    return engine


def test_selected_subject_review_routes_chapter_after_review_and_preserves_score(monkeypatch):
    client = Mock()
    client.generate.return_value = json.dumps({'reason': 'Chemical reaction.', 'subject': 'Chemistry'})
    candidates = [('Physics', .64), ('Chemistry', .34), ('Biology', .02)]
    engine = engine_with_subjects(monkeypatch, candidates, client)
    result = engine.classify('An educational question.')
    assert result['subject'] == 'Chemistry' and result['raw_subject'] == 'Physics'
    assert result['confidence'] == .64 and result['subject_margin'] == pytest.approx(.30)
    assert result['subject_candidates'] == candidates and result['subject_reviewed']
    engine.predict_chapter.assert_called_once_with('An educational question.', 'Chemistry')
    client.generate.assert_called_once()


@pytest.mark.parametrize('response', ['offline', 'Uncertain subject', 'Biology'])
def test_failed_or_unsupported_review_cannot_silently_change_route(monkeypatch, response):
    client = Mock()
    if response == 'offline':
        client.generate.side_effect = OllamaError('offline')
    else:
        client.generate.return_value = json.dumps({'reason': 'unclear', 'subject': response})
    engine = engine_with_subjects(monkeypatch, [('Physics', .64), ('Chemistry', .34)], client)
    result = engine.classify('An educational question.')
    assert result['subject'] == result['raw_subject'] == 'Physics'
    assert any('tentative' in warning for warning in result['warnings'])
    client.generate.assert_called_once()


def test_high_confidence_classifier_path_skips_subject_review(monkeypatch):
    client = Mock()
    engine = engine_with_subjects(monkeypatch, [('Physics', .95), ('Chemistry', .04)], client)
    result = engine.classify('An educational question.')
    assert result['subject'] == 'Physics' and not result['subject_reviewed']
    client.generate.assert_not_called()


def test_existing_below_060_review_still_allows_all_five_subjects(monkeypatch):
    client = Mock()
    client.generate.return_value = json.dumps({'reason': 'Living systems.', 'subject': 'Biology'})
    engine = engine_with_subjects(monkeypatch, [('Physics', .45), ('Chemistry', .4), ('Biology', .15)], client)
    result = engine.classify('An educational question.')
    assert result['subject'] == 'Biology'
    assert len(client.generate.call_args.kwargs['schema']['properties']['subject']['enum']) == 6


def test_new_chapter_policy_returns_supported_child_and_outage_abstains():
    from classification import Classifier
    client = Mock()
    client.chapter.return_value = 'Principles of Inheritance and Variation'
    engine = Classifier(None, client, chapter_policies={'Biology': 'taxonomy_four'})
    result = engine.predict_chapter('Explain Mendelian inheritance.', 'Biology')
    assert result[0] == 'Principles of Inheritance and Variation'
    assert 'Curriculum-corrected' in result[1]
    assert len(client.chapter.call_args.args[1]) == 4
    client.reset_mock()
    client.chapter.side_effect = OllamaError('offline')
    result = engine.predict_chapter('Explain Mendelian inheritance.', 'Biology')
    assert result[0] == 'Uncertain chapter' and result[2] == ['offline']
    assert client.chapter.call_count == 1


def test_policy_revision_invalidates_old_routing_but_keeps_duplicate_protection():
    from workflow import ANSWER_RESULT_REVISION, run_workflow
    engine = Mock()
    engine.classify.return_value = {'subject': 'Biology', 'chapter': 'Principles of Inheritance and Variation', 'difficulty': 'Easy'}
    answer = Mock(return_value={'status': 'ok', 'final_answer': '25%'})
    state = {'workflow_result': {'question': 'q', 'classification': {'chapter': 'Anatomy of Flowering Plants'},
             'answer': {'status': 'ok'}, 'answer_revision': ANSWER_RESULT_REVISION, 'error': None}}
    result = run_workflow('q', engine, answer, state, classification_revision='phase2-test')
    assert result['classification']['chapter'] == 'Principles of Inheritance and Variation'
    assert result['classification_revision'] == 'phase2-test'
    assert result['answer_revision'] == ANSWER_RESULT_REVISION
    engine.classify.assert_called_once()
    answer.assert_called_once()
    assert run_workflow('q', engine, answer, state, classification_revision='phase2-test') is result
    assert engine.classify.call_count == answer.call_count == 1


def test_policy_revision_refresh_happens_before_streamlit_disables_submit():
    from workflow import clear_stale
    state = {'workflow_result': {'question': 'q', 'answer': {'status': 'ok'}, 'classification_revision': 'old'}}
    clear_stale(state, 'q', 'new')
    assert 'workflow_result' not in state


def test_unselected_review_policies_cannot_be_activated_in_application():
    from classification import Classifier
    with pytest.raises(ValueError, match='selected subject'):
        Classifier(None, subject_policy='threshold_080')
    with pytest.raises(ValueError, match='development-selected'):
        Classifier(None, chapter_policies={'Chemistry': 'expanded_eight'})
