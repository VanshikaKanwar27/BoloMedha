import os

import pytest

from answer_generator import generate_answer_result
from classification import Classifier, load_models

pytestmark = [pytest.mark.integration, pytest.mark.skipif(os.getenv('ROBOVAANI_INTEGRATION') != '1', reason='Set ROBOVAANI_INTEGRATION=1 for local model integration tests.')]


def test_installed_subject_and_chapter_models():
    engine = Classifier(load_models())
    result = engine.classify('Find the derivative of 5*x^4 with respect to x.')
    assert result['subject'] == 'Mathematics'
    assert result['chapter'] == 'Differentiation'
    assert 0 <= result['confidence'] <= 1


def test_live_answer_generation():
    result = generate_answer_result('Calculate the acceleration for force 18 N and mass 6 kg.',
                                     'Physics', "Newton's Laws of Motion", 'Easy')
    assert result['status'] in ('ok', 'uncertain')
    assert result['steps'] and '3' in result['final_answer']
    assert not result['math_validation']['incorrect']


@pytest.fixture(scope='module')
def live_workflow_rows():
    from test_prototype_live import run
    _, rows = run()
    return {row['id']: row for row in rows}


@pytest.mark.parametrize('identifier', [f'E{i:02d}' for i in range(1, 17)])
def test_live_complete_workflow(identifier, live_workflow_rows):
    row = live_workflow_rows[identifier]
    assert not row['error'], row['error']
    assert row['schema_success'] and row['duplicate_prevented'] and row['stale_cleared']
    assert row['status_matches'], f"Expected {row['expected_status']}; got {row['status']}"
    if row['expected_subject']:
        assert row['subject_matches'], f"Expected {row['expected_subject']}; got {row['subject']}"
    assert not row['deterministic_disagreement']
    assert row['reference_conflicts'] == 0
    if row['example_check_checked']:
        assert row['example_check_valid']


def test_real_connection_failure_and_recovery():
    import socket
    from local_config import BASE, Settings
    from ollama_client import OllamaClient
    from evaluation_utils import new_run, save_json
    from workflow import run_workflow
    question = 'Differentiate 3*x^2 with respect to x.'
    engine = Classifier(load_models())
    state, calls = {}, []
    def generate(*args):
        calls.append(args)
        return generate_answer_result(*args, client=engine.client)
    # Reserve a loopback port without listening: connection refusal, while the
    # real Ollama service and other app sessions continue running.
    with socket.socket() as reserved:
        reserved.bind(('127.0.0.1', 0))
        engine.client = OllamaClient(Settings(ollama_url=f'http://127.0.0.1:{reserved.getsockname()[1]}'))
        failed = run_workflow(question, engine, generate, state)
        assert failed['answer'] is None and 'Cannot connect' in failed['error']
        assert 'fallback' in failed['classification']['chapter_method']
        output = new_run(BASE / 'results/prototype_v2/end_to_end', 'recovery')
        save_json(output / 'connection_failure.json', failed)
    engine.client = OllamaClient()
    recovered = run_workflow(question, engine, generate, state)
    save_json(output / 'recovered.json', recovered)
    assert not recovered['error'] and recovered['answer']
    assert 'fallback' not in recovered['classification']['chapter_method']
    assert not recovered['answer']['math_validation']['incorrect']
    assert run_workflow(question, engine, generate, state) is recovered
    assert len(calls) == 2
