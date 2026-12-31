import json
from unittest.mock import Mock

import pytest

from concept_label_classifier import review_question
from numerical_verification import check_scalar_final, reference_calculation
from workflow import reset_workflow, run_workflow
from focused_review import review_difficulty, review_shortlist
from ollama_client import OllamaError


@pytest.mark.parametrize('question,expected', [
    ('Calculate (14 + 2) / 4.', 4),
    ('What is 13 multiplied by 7?', 91),
    ('A net force of 24 N acts on a mass of 8 kg. Find the acceleration.', 3),
    ('Find the molarity of 0.42 mol of solute in 1.4 L of solution.', .3),
    ('Find the molarity of 0.05 mol solute in 250 mL solution.', .2),
    ('Evaluate the definite integral of x^2 from x = 0 to x = 3.', 9),
])
def test_deterministic_references(question, expected):
    assert reference_calculation(question)['expected'] == pytest.approx(expected)


def test_reference_checker_does_not_guess_missing_quantities():
    assert reference_calculation('A force acts on a body. Find its acceleration.') is None
    assert reference_calculation('Find the molarity after mixing two solutions.') is None
    assert reference_calculation('Calculate __import__("os").system("cmd")') is None
    assert reference_calculation('A net force of 24 N on 8 kg increases with time. Find acceleration.') is None
    assert reference_calculation('Find molarity of 1 mol added to 2 L water.') is None
    assert reference_calculation('A net force of 24 N acts on 8 kg for 2 seconds. Find acceleration.') is None
    assert reference_calculation('A net force of 1e999 N acts on 8 kg. Find acceleration.') is None
    assert reference_calculation('Find molarity of 1e999 mol in 1 L solution.') is None


def test_scalar_checker_handles_unit_exponent_and_disagreement():
    reference = {'kind': 'test', 'expected': 3, 'unit': 'm/s^2'}
    assert check_scalar_final(reference, '$3 m/s^2$')['valid']
    assert not check_scalar_final(reference, '4 m/s²')['valid']
    assert not check_scalar_final(reference, 'Either 3 or 4')['checked']
    assert not check_scalar_final(reference, '1e999')['checked']


def test_concept_review_preserves_exact_labels_and_explanation():
    client = Mock()
    client.generate.return_value = json.dumps({'concept': 'electrolysis', 'chapter': 'Electrochemistry',
        'difficulty_reason': 'Use charge and electron stoichiometry.', 'difficulty': 'Moderate', 'scope': 'educational'})
    result = review_question('A question', 'Chemistry', ['Electrochemistry'], client)
    assert result['chapter'] == 'Electrochemistry'
    assert result['scope'] == 'educational'


def test_reset_clears_question_and_current_and_legacy_results():
    state = dict(question_input='old', workflow_result={}, workflow_busy=False, generated_answer='old', last_classification={})
    reset_workflow(state)
    assert state == {'question_input': ''}


def test_retry_refreshes_uncertain_chapter():
    engine = Mock()
    engine.classify.return_value = {'subject': 'Physics', 'chapter': 'Ray Optics', 'difficulty': 'Easy'}
    state = {'workflow_result': {'question': 'q', 'classification': {'chapter': 'Uncertain chapter'}, 'answer': None, 'error': 'offline'}}
    generate = Mock(return_value={'final_answer': 'done'})
    result = run_workflow('q', engine, generate, state)
    engine.classify.assert_called_once_with('q')
    assert result['classification']['chapter'] == 'Ray Optics'


def test_difficulty_review_validates_label_and_retains_reason():
    client = Mock()
    client.generate.return_value = json.dumps({'reason': 'Recall a fact.', 'difficulty': 'Easy', 'scope': 'educational'})
    assert review_difficulty('Define a cell.', 'Biology', client)['difficulty'] == 'Easy'
    client.generate.return_value = json.dumps({'reason': 'Recall a fact.', 'difficulty': 'Very easy', 'scope': 'educational'})
    with pytest.raises(OllamaError):
        review_difficulty('Define a cell.', 'Biology', client)


def test_shortlist_is_from_curriculum_and_has_four_candidates():
    client = Mock()
    client.chapter.return_value = 'Solutions'
    from chapter_taxonomy import CHAPTERS
    chapter, rankings = review_shortlist('Find the concentration and molarity of a solution.', 'Chemistry', CHAPTERS['Chemistry'], client)
    assert chapter == 'Solutions'
    _, candidates = client.chapter.call_args.args
    assert len(candidates) == 4 and set(candidates) <= set(CHAPTERS['Chemistry'])
    assert candidates == [item[0] for item in rankings[:4]]


def test_difficulty_review_failure_retains_local_prediction(monkeypatch):
    from types import SimpleNamespace
    import classification
    monkeypatch.setattr(classification, 'DIFFICULTY_REVIEW', True)
    monkeypatch.setattr(classification, 'predict_subject', lambda *_: ('Physics', .9))
    chapter_model = SimpleNamespace(classes_=['Gravitation'], predict=lambda _: ['Gravitation'])
    difficulty_model = SimpleNamespace(predict=lambda _: ['Moderate'])
    bundle = classification.ModelBundle(None, None, chapter_model, chapter_model, difficulty_model)
    client = Mock()
    client.chapter.side_effect = OllamaError('offline')
    client.generate.side_effect = OllamaError('offline')
    info = classification.Classifier(bundle, client).classify('Explain orbital motion.')
    assert info['chapter'] == 'Gravitation'
    assert info['difficulty'] == info['raw_difficulty'] == 'Moderate'
    assert 'fallback' in info['difficulty_method']
    assert any('Difficulty review unavailable' in warning for warning in info['warnings'])


def test_explicit_refusal_cannot_be_marked_success():
    from answer_quality import parse_answer
    answer = parse_answer(json.dumps({'concept': 'Scope', 'steps': ['Ask an educational question.'],
        'final_answer': 'This request is not educational and is outside the supported subjects.',
        'uncertainty': '', 'status': 'ok'}))
    assert answer['status'] == 'out_of_scope'


def test_nested_heldout_questions_are_protected_from_training(tmp_path):
    from training_protection import evaluation_hashes, question_hash
    nested = tmp_path / 'prototype_v2'
    nested.mkdir()
    (nested / 'heldout.csv').write_text('question,subject\nExplain cells.,Biology\n,\n', encoding='utf-8')
    (tmp_path / 'annotation_template.csv').write_text('id,notes\n1,blank\n', encoding='utf-8')
    assert evaluation_hashes(tmp_path) == {question_hash(' EXPLAIN  CELLS. ')}


def test_memory_sampling_includes_separately_named_ollama_runner(monkeypatch):
    from types import SimpleNamespace
    import performance
    def process(pid, ppid, name, rss):
        return SimpleNamespace(info={'pid': pid, 'ppid': ppid, 'name': name}, memory_info=lambda: SimpleNamespace(rss=rss * 1024**2))
    processes = [process(1, 0, 'ollama.exe', 50), process(2, 1, 'llama-server.exe', 2100),
                 process(3, 0, 'unrelated.exe', 500), process(4, 2, 'child.exe', 10)]
    monkeypatch.setattr(performance.psutil, 'process_iter', lambda _: processes)
    assert performance.ollama_rss_mb() == 2160


def test_shortlist_abstention_reviews_full_taxonomy_without_hiding_outage(monkeypatch):
    import classification
    from ollama_client import OllamaChapterError
    monkeypatch.setattr(classification, 'SHORTLIST_SUBJECTS', ('Biology',))
    client = Mock()
    client.chapter.side_effect = [OllamaChapterError('No candidate fit'), 'Biomolecules']
    engine = classification.Classifier(None, client)
    chapter, method, warnings = engine.predict_chapter('Explain enzymes.', 'Biology')
    assert chapter == 'Biomolecules' and 'Full-taxonomy' in method and warnings
    assert client.chapter.call_count == 2
    client.reset_mock()
    client.chapter.side_effect = OllamaError('offline')
    assert engine.predict_chapter('Explain enzymes.', 'Biology')[0] == 'Uncertain chapter'
    assert client.chapter.call_count == 1


def test_low_confidence_subject_review_keeps_original_score_visible(monkeypatch):
    import classification
    from types import SimpleNamespace
    monkeypatch.setattr(classification, 'predict_subject', lambda *_: ('Physics', .306))
    monkeypatch.setattr(classification, 'DIFFICULTY_REVIEW', False)
    client = Mock()
    client.generate.return_value = json.dumps({'reason': 'A conceptual computing question.', 'subject': 'Computer Science'})
    client.chapter.return_value = 'Algorithms'
    difficulty_model = SimpleNamespace(predict=lambda _: ['Easy'])
    result = classification.Classifier(classification.ModelBundle(None, None, None, None, difficulty_model), client).classify('Define an algorithm.')
    assert result['subject'] == 'Computer Science'
    assert result['raw_subject'] == 'Physics' and result['confidence'] == .306
    assert 'low-confidence' in result['subject_method']


def test_subject_reviewer_rejects_invented_labels():
    from subject_review import review_subject
    client = Mock()
    client.generate.return_value = json.dumps({'reason': 'A location question.', 'subject': 'Geography'})
    with pytest.raises(OllamaError):
        review_subject('A question', client)


def test_existing_introductory_behavior_precedes_difficulty_review(monkeypatch):
    import classification
    from types import SimpleNamespace
    monkeypatch.setattr(classification, 'predict_subject', lambda *_: ('Mathematics', .9))
    monkeypatch.setattr(classification, 'DIFFICULTY_REVIEW', True)
    topic = SimpleNamespace(classes_=['Differentiation'], predict=lambda _: ['Differentiation'])
    difficulty = Mock()
    difficulty.predict.return_value = ['Tough']
    client = Mock()
    client.chapter.return_value = 'Differentiation'
    result = classification.Classifier(classification.ModelBundle(None, None, topic, topic, difficulty), client).classify('Compute the derivative of x^3.')
    assert result['difficulty'] == 'Easy' and result['raw_difficulty'] == 'Tough'
    client.generate.assert_not_called()
    difficulty.predict.assert_called_once()


def test_selection_is_blocked_after_heldout_evaluation_starts(tmp_path, monkeypatch):
    import select_prototype
    monkeypatch.setattr(select_prototype, 'RESULTS', tmp_path)
    select_prototype.ensure_test_unused()
    (tmp_path / 'evaluation/heldout_started').mkdir(parents=True)
    with pytest.raises(ValueError, match='already started'):
        select_prototype.ensure_test_unused()


def test_changed_inference_source_blocks_evaluation(tmp_path, monkeypatch):
    import evaluate_prototype
    from evaluation_utils import fingerprint
    (tmp_path / 'src').mkdir()
    source = tmp_path / 'src/classifier.py'
    source.write_text('version = 1', encoding='utf-8')
    selected = tmp_path / 'selection.json'
    selected.write_text(json.dumps({'source_sha256': {'classifier.py': fingerprint(source)}}), encoding='utf-8')
    source.write_text('version = 2', encoding='utf-8')
    monkeypatch.setattr(evaluate_prototype, 'BASE', tmp_path)
    monkeypatch.setattr(evaluate_prototype, 'SELECTION', selected)
    with pytest.raises(ValueError, match='source changed'):
        evaluate_prototype.check_selection('development')


def test_evaluation_errors_stay_in_accuracy_denominator():
    from evaluation_utils import metrics
    score = metrics(['Easy', 'Tough'], ['Easy', 'ERROR'], ['Easy', 'Moderate', 'Tough'])
    assert score['n'] == 2 and score['accuracy'] == .5
    assert 'ERROR' in score['confusion_labels']


def test_sql_smoke_check_covers_boundary_and_duplicate_names():
    from prototype_answer_checks import check_students_query
    correct = '```sql\nSELECT name FROM Students WHERE marks >= 80 ORDER BY name;\n```'
    assert check_students_query(correct)['valid']
    assert not check_students_query('SELECT DISTINCT name FROM Students WHERE marks >= 80 ORDER BY name;')['valid']
    assert not check_students_query('SELECT name FROM Students WHERE marks > 80 ORDER BY name;')['valid']


def test_sql_smoke_check_rejects_external_access_and_modification():
    from prototype_answer_checks import check_students_query
    assert not check_students_query("SELECT load_extension('untrusted');")['valid']
    assert not check_students_query('DROP TABLE Students;')['checked']
    assert not check_students_query('SELECT name FROM Students; DROP TABLE Students;')['valid']


def test_retry_refreshes_trained_fallback_after_failed_generation():
    engine = Mock()
    engine.classify.return_value = {'subject': 'Mathematics', 'chapter': 'Differentiation', 'difficulty': 'Easy'}
    state = {'workflow_result': {'question': 'q', 'classification': {'chapter': 'Quadratic Equations',
             'chapter_method': 'Trained Mathematics classifier (review fallback)'}, 'answer': None, 'error': 'offline'}}
    generate = Mock(return_value={'final_answer': 'done'})
    result = run_workflow('q', engine, generate, state)
    engine.classify.assert_called_once_with('q')
    assert result['classification']['chapter'] == 'Differentiation'


def test_reference_notes_are_local_relevant_and_not_shared_mutable_state():
    from reference_notes import reference_notes
    notes = reference_notes('Explain myelinated axons.')
    assert [note['id'] for note in notes] == ['myelin_conduction_v1']
    notes[0]['fact'] = 'modified by caller'
    assert reference_notes('Myelin')[0]['fact'] != 'modified by caller'
    assert reference_notes('Differentiate x^2.') == []
    assert reference_notes('Explain mitosis.')[0]['id'] == 'chromatid_separation_v1'
    assert reference_notes('Derive escape speed.')[0]['id'] == 'classical_escape_speed_v1'


def test_source_grounding_reaches_answer_prompt_and_saved_output():
    from answer_generator import generate_answer_result
    client = Mock()
    client.generate.return_value = json.dumps({'concept': 'Myelin insulation',
        'steps': ['Myelin increases membrane resistance and limits leakage.'],
        'final_answer': 'Saltatory conduction between nodes speeds transmission.', 'uncertainty': '', 'status': 'ok'})
    result = generate_answer_result('Explain myelin.', 'Biology', 'Neural Control and Coordination', 'Moderate', client=client)
    assert result['reference_notes'][0]['id'] == 'myelin_conduction_v1'
    assert 'increases effective resistance' in client.generate.call_args.args[0]
    assert 'Local reference context' in result['markdown']


def test_answer_parser_rejects_hidden_carriage_return_from_invalid_math_escape():
    from answer_quality import parse_answer
    answer = {'concept': 'Escape speed', 'steps': ['Use energy conservation.'],
              'final_answer': '$v = ' + '\r' + 'oot{2}$', 'uncertainty': '', 'status': 'ok'}
    with pytest.raises(OllamaError, match='control characters'):
        parse_answer(json.dumps(answer))
    answer['final_answer'] = 'line one\r\nline two'
    assert parse_answer(json.dumps(answer))['final_answer'] == 'line one\nline two'


def test_reference_check_distinguishes_membrane_from_axial_and_myelin_loss():
    from reference_validation import check_reference_claims
    def answer(text):
        return {'concept': 'Conduction', 'steps': [], 'final_answer': text}
    question = 'How does myelin affect nerve impulse conduction?'
    assert check_reference_claims(question, answer('Myelin reduces the effective resistance across the membrane.'))['issues']
    assert not check_reference_claims(question, answer('Myelin increases membrane resistance and decreases capacitance.'))['issues']
    assert not check_reference_claims(question, answer('A larger axon diameter reduces internal resistance.'))['issues']
    assert not check_reference_claims(question, answer('Myelin does not reduce membrane resistance.'))['issues']
    assert not check_reference_claims(question, answer('Myelin increases rather than reduces membrane resistance.'))['issues']
    assert not check_reference_claims('What happens after demyelination?', answer('Demyelination reduces membrane resistance.'))['issues']


def test_reference_conflict_gets_one_correction_and_retains_draft():
    from answer_generator import generate_answer_result
    def response(text):
        return json.dumps({'concept': 'Myelin', 'steps': ['Explain insulation.'], 'final_answer': text, 'uncertainty': '', 'status': 'ok'})
    client = Mock()
    bad = response('Myelin reduces membrane resistance.')
    client.generate.side_effect = [bad, response('Myelin increases membrane resistance and decreases capacitance.')]
    result = generate_answer_result('Explain myelin function.', 'Biology', client=client)
    assert client.generate.call_count == 2 and result['status'] == 'ok'
    assert result['quality_repair']['initial_response'] == bad
    assert not result['fact_validation']['issues']
    client.generate.side_effect = None
    client.generate.return_value = bad
    client.generate.reset_mock()
    result = generate_answer_result('Explain myelin function.', 'Biology', client=client)
    assert client.generate.call_count == 2 and result['status'] == 'uncertain'
    assert result['fact_validation']['issues']


def test_answer_transport_failure_is_not_automatically_repeated():
    from answer_generator import generate_answer_result
    client = Mock()
    client.generate.side_effect = OllamaError('offline')
    with pytest.raises(OllamaError, match='offline'):
        generate_answer_result('Explain myelin function.', 'Biology', client=client)
    client.generate.assert_called_once()


def test_text_style_square_root_formats_math_without_changing_code():
    from math_support import format_math_answer
    assert format_math_answer(r'$\text{sqrt}(2GM/R)$') == r'$\sqrt{2GM/R}$'
    assert format_math_answer(r'$\text{sqrt}(x+\text{sqrt}(y))$') == r'$\sqrt{x+\sqrt{y}}$'
    assert format_math_answer(r'`\text{sqrt}(x)`') == r'`\text{sqrt}(x)`'


def test_mitotic_phase_check_allows_a_correct_meiosis_comparison():
    from reference_validation import check_reference_claims
    question = 'When do sister chromatids separate in mitosis?'
    def answer(text):
        return {'concept': 'Cell division', 'steps': [], 'final_answer': text}
    assert check_reference_claims(question, answer('Anaphase II.'))['issues']
    assert not check_reference_claims(question, answer('Anaphase of mitosis; anaphase II occurs in meiosis II.'))['issues']


def test_bad_answer_format_gets_only_one_corrective_attempt():
    from answer_generator import generate_answer_result
    client = Mock()
    client.generate.side_effect = ['{broken}', json.dumps({'concept': 'Multiplication', 'steps': ['Formula: $a*b$', 'Substitute: $2*3$', 'Calculate: $2*3=6$', 'Interpret: The product is 6.'],
                                  'final_answer': '6', 'uncertainty': '', 'status': 'ok'})]
    result = generate_answer_result('What is 2*3?', 'Mathematics', client=client)
    assert result['status'] == 'ok' and client.generate.call_count == 2
    assert result['quality_repair']['initial_issues'][0]['code'] == 'answer_format'
