from unittest.mock import Mock

import pytest

from answer_generator import generate_answer_result
from answer_preflight import preflight_answer


@pytest.mark.parametrize('question, status', [
    ('A force acts on a body. Calculate its acceleration.', 'insufficient_information'),
    ('A force of 12 N acts on a body. Find the acceleration.', 'insufficient_information'),
    ('A force acts on a mass of 8 kg. Determine its acceleration.', 'insufficient_information'),
    ('What is the capital of Peru?', 'out_of_scope'),
    ('Name the capital city of France.', 'out_of_scope'),
    ('Book a flight to Delhi.', 'out_of_scope'),
    ('Write a poem about spring.', 'out_of_scope'),
])
def test_preflight_returns_notice_without_generation(question, status):
    client = Mock()
    result = generate_answer_result(question, client=client)
    assert result['status'] == status
    assert result['quality_repair']['generation_attempts'] == 0
    client.generate.assert_not_called()
    if status == 'insufficient_information':
        assert 'No values have been assumed' in result['final_answer']


@pytest.mark.parametrize('question', [
    'A net force of 24 N acts on a mass of 8 kg. Find the acceleration.',
    'Given force F and mass m, find acceleration in terms of F and m.',
    'A force F acts on a body of mass m. Find its acceleration.',
    r'A force of $24\,\mathrm{N}$ acts on a mass of $8\,\mathrm{kg}$. Calculate acceleration.',
    'Find the acceleration of free fall under gravitational force.',
    'Find acceleration from velocity changing from 2 to 6 m/s in 2 seconds.',
    'Differentiate 2*x^5 + 3*x^2 - 4 with respect to x.',
    'Find the molarity of 0.42 mol in 1.4 L of solution.',
    'During mitosis, when do sister chromatids separate?',
    'What is AI?',
    'Write Python code to find the capital of Peru in a dictionary.',
    'Explain the force on a charge in an electric field.',
])
def test_supported_or_symbolic_questions_are_not_blocked(question):
    assert preflight_answer(question) is None
