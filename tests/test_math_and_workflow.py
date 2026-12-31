from unittest.mock import Mock

import pytest

from evaluation_utils import metrics
from math_support import format_math_answer, safe_expression, validate_math
from workflow import clear_stale, run_workflow


def test_latex_formatting_preserves_code_links_and_prose():
    assert format_math_answer(r'Use \(x^2\) and \[x=2\]') == 'Use $x^2$ and \n\n$$\nx=2\n$$\n\n'
    text = r'`\(not math\)` [Docs](https://example.test) [1, 2] (x=1)'
    assert format_math_answer(text) == text
    assert format_math_answer('```python\nx = [1, 2]\n```') == '```python\nx = [1, 2]\n```'


@pytest.mark.parametrize('expression', ['__import__("os")', 'open("x")', 'x.__class__', '[1,2]', '2**10000', '2**(8**8)', '1/0', 'True'])
def test_expression_rejects_unsafe_or_unbounded_input(expression):
    with pytest.raises((ValueError, SyntaxError)):
        safe_expression(expression)


def test_arithmetic_and_symbolic_validation():
    assert safe_expression('(3+5)/2') == 4
    result = validate_math('$2 + 3 = 5$\n$x*(x+1) = x^2 + x$\n$8/2 = 5$')
    assert [r['valid'] for r in result['checks']] == [True, True, False]
    assert result['incorrect'] is True
    assert validate_math('Force is 20 N')['checks'] == []


def test_symbolic_degree_is_bounded_before_expansion():
    with pytest.raises(ValueError, match='degree'):
        safe_expression('((x+1)**8)**8', symbolic=True)


def test_missing_image_never_calls_model():
    from answer_generator import generate_answer_result
    client = Mock()
    result = generate_answer_result('Calculate the angle in [IMAGE].', client=client)
    assert result['status'] == 'insufficient_information'
    assert 'insufficient' in result['final_answer']
    client.generate.assert_not_called()


def test_symbolic_equation_is_not_mistaken_for_an_identity():
    result = validate_math('$x^2 = 4$')
    assert not result['incorrect'] and result['checks'][0]['valid'] is None


def test_derivative_final_is_verified_against_question():
    from math_support import verify_derivative_final
    question = 'Differentiate 5*x^4 - 2*x + 7 with respect to x.'
    assert verify_derivative_final(question, '$20x^3 - 2$')['valid']
    assert not verify_derivative_final(question, '$20x^3 - 2x$')['valid']
    assert not verify_derivative_final('Differentiate sin(x).', '$cos(x)$')['checked']
    assert not verify_derivative_final('Find the second derivative of x^3.', '$6x$')['checked']


def test_wrong_derivative_is_disclosed_in_answer():
    import json
    from answer_generator import generate_answer_result
    client = Mock()
    client.generate.return_value = json.dumps({'concept': 'Derivative', 'steps': ['Apply power rule.'],
        'final_answer': '$20x^3 - 2x$', 'uncertainty': '', 'status': 'ok'})
    result = generate_answer_result('Differentiate 5*x^4 - 2*x + 7 with respect to x.', client=client)
    assert result['status'] == 'uncertain'
    assert result['math_validation']['incorrect']
    assert '20*x**3 - 2' in result['uncertainty']


def classifier():
    engine = Mock()
    engine.classify.return_value = {'subject': 'Physics', 'chapter': 'Work Power & Energy', 'difficulty': 'Easy'}
    return engine


def test_one_click_and_rerun_do_not_duplicate():
    engine, generate, state = classifier(), Mock(return_value={'final_answer': '24 J'}), {}
    result = run_workflow('question', engine, generate, state)
    assert result['answer']['final_answer'] == '24 J'
    assert run_workflow('question', engine, generate, state) is result
    engine.classify.assert_called_once()
    generate.assert_called_once()


def test_changed_input_clears_previous_answer():
    state = {'workflow_result': {'question': 'old', 'answer': 'old answer'}}
    clear_stale(state, 'new')
    assert 'workflow_result' not in state


def test_generation_failure_keeps_classification_for_retry():
    engine, state = classifier(), {}
    generate = Mock(side_effect=[RuntimeError('Ollama offline'), {'final_answer': 'done'}])
    first = run_workflow('question', engine, generate, state)
    assert first['error'] == 'Ollama offline' and first['classification']
    assert not state['workflow_busy']
    second = run_workflow('question', engine, generate, state)
    assert second['error'] is None and second['answer']
    engine.classify.assert_called_once()


def test_classification_failure_can_retry():
    engine, state = classifier(), {}
    engine.classify.side_effect = [FileNotFoundError('missing model'), {'subject': 'Physics', 'chapter': 'x', 'difficulty': 'Easy'}]
    generate = Mock(return_value={'final_answer': 'done'})
    assert run_workflow('q', engine, generate, state)['error'] == 'missing model'
    assert generate.call_count == 0
    assert run_workflow('q', engine, generate, state)['answer']


def test_metrics_keep_failed_predictions_in_denominator():
    result = metrics(['Easy', 'Tough'], ['Easy', 'ERROR'], ['Easy', 'Moderate', 'Tough'])
    assert result['accuracy'] == .5
    assert result['n'] == 2 and 'ERROR' in result['confusion_labels']


def test_shared_chapter_name_under_wrong_subject_is_incorrect():
    from evaluate_local import metric_targets
    rows = [{'subject': 'Physics', 'chapter': 'Thermodynamics', 'predicted_subject': 'Chemistry', 'predicted_chapter': 'Thermodynamics'}]
    actual, predicted = metric_targets('chapter_end_to_end', rows, 'chapter', 'predicted_chapter')
    assert metrics(actual, predicted)['accuracy'] == 0
