import json
from collections import Counter
from unittest.mock import Mock

import pytest

from answer_generator import generate_answer_result
from answer_quality import answer_markdown
from question_tasks import requested_outputs
from answer_verification import deterministic_repair, task_references

GENETICS = 'Two heterozygous pea plants (Tt × Tt) are crossed, where T is dominant for tallness. What are the genotype and phenotype ratios, and what is the probability of a short offspring?'
PARALLEL = 'Two resistors of 6 Ω and 3 Ω are connected in parallel across a 12 V battery. Calculate equivalent resistance, total current and current through each resistor.'
NUMBERED = 'For Tt × Tt, T is dominant for tall and t is recessive for short. (a) Show a Punnett square. (b) Give the genotype ratio. (c) Give the phenotype ratio. (d) Give the probability of short offspring.'


def draft(final, outputs=None, steps=None):
    result = {'concept': 'Mendelian inheritance.', 'steps': steps or ['Calculate the probability of short offspring.'],
              'final_answer': final, 'status': 'ok', 'uncertainty': ''}
    if outputs is not None:
        result['outputs'] = outputs
    return result


def bad_genetics():
    return draft('Punnett square: TT, Tt, Tt, Tt. Genotype ratio 1:2:1. Phenotype ratio 3:1. Probability of a short offspring is 50%.',
                 outputs={'genotype_ratio': 'TT:Tt:tt = 1:2:1', 'phenotype_ratio': 'Tall:short = 3:1',
                          'recessive_probability': '50%', 'punnett_square': '| | T | t |\n|---|---|---|\n| T | TT | Tt |\n| t | Tt | Tt |'})


def generate(question, value):
    client = Mock(); client.generate.return_value = json.dumps(value)
    return generate_answer_result(question, client=client), client


@pytest.mark.parametrize('question', [GENETICS, NUMBERED])
def test_exact_bad_square_and_50_percent_get_complete_consistent_replacement(question):
    result, client = generate(question, bad_genetics())
    assert client.generate.call_count == 1
    assert result['status'] == 'ok' and result['quality_repair']['method'] == 'deterministic_reference'
    assert result['quality_repair']['correction_attempts'] == 1
    assert result['outputs']['genotype_ratio'] == 'TT:Tt:tt = 1:2:1'
    assert '3:1' in result['outputs']['phenotype_ratio'] and '25%' in result['outputs']['recessive_probability']
    square = result['outputs']['punnett_square']
    import re
    assert Counter(re.findall(r'\b(?:TT|Tt|tt)\b', square)) == Counter(['TT', 'Tt', 'Tt', 'tt'])
    assert '| t | Tt | tt |' in result['final_answer']
    assert '50%' not in '\n'.join([result['concept'], *result['steps'], result['final_answer']])
    assert '50%' in result['quality_repair']['initial_response']
    assert result['task_verification']['checks']['monohybrid']['valid']


def test_numbered_genetics_requests_are_not_duplicated_into_unrepairable_parts():
    tasks = requested_outputs(NUMBERED)
    assert {t['id'] for t in tasks} == {'genotype_ratio', 'phenotype_ratio', 'recessive_probability', 'punnett_square'}
    assert deterministic_repair(tasks, task_references(NUMBERED, tasks)) is not None


@pytest.mark.parametrize('location', ['concept', 'steps', 'final_answer'])
def test_right_structured_outputs_cannot_mask_wrong_displayed_probability(location):
    tasks = requested_outputs(GENETICS)
    value = deterministic_repair(tasks, task_references(GENETICS, tasks))
    if location == 'steps':
        value[location] = ['The probability of a short offspring is 50%.']
    else:
        value[location] = 'The probability of a short offspring is 50%.'
    result, _ = generate(GENETICS, value)
    assert result['status'] == 'ok' and result['quality_repair']['correction_attempts'] == 1
    assert any(i['code'] == 'genetics_display_conflict' for i in result['quality_repair']['initial_issues'])
    assert '50%' not in result['markdown']


def test_right_structured_outputs_cannot_mask_wrong_visible_punnett_table():
    tasks = requested_outputs(GENETICS)
    value = deterministic_repair(tasks, task_references(GENETICS, tasks))
    value['final_answer'] = bad_genetics()['outputs']['punnett_square']
    result, _ = generate(GENETICS, value)
    assert result['quality_repair']['correction_attempts'] == 1 and result['status'] == 'ok'
    assert '| t | Tt | tt |' in result['final_answer']


def test_genetics_repair_also_handles_unparseable_first_draft():
    client = Mock(); client.generate.return_value = '{not JSON'
    result = generate_answer_result(GENETICS, client=client)
    assert client.generate.call_count == 1 and result['status'] == 'ok'
    assert '25%' in result['final_answer']


def test_unhandled_extra_task_keeps_uncertain_and_separates_invalid_draft():
    question = NUMBERED + ' (e) Explain genetic linkage.'
    result, client = generate(question, bad_genetics())
    assert client.generate.call_count == 2 and result['status'] == 'uncertain'
    assert result['quality_repair']['correction_attempts'] == 1
    assert '50%' in result['rejected_draft']['final_answer']
    assert '50%' not in result['final_answer'] and '50%' not in result['markdown']
    assert 'No complete verified replacement' in result['final_answer']
    assert '25%' in result['verified_reference']['final_answer']
    assert '| t | Tt | tt |' in result['verified_reference']['final_answer']
    assert result['verified_reference']['validation']['valid']
    assert 'Verified reference' in answer_markdown(result)


def test_correct_parallel_values_with_instruction_only_steps_are_fully_worked():
    value = draft('Equivalent resistance = 2 ohm; total current = 6 A; R1 current = 2 A; R2 current = 4 A.',
                  outputs={'equivalent_resistance': '2 ohm', 'total_current': '6 A', 'branch_current_1': '2 A', 'branch_current_2': '4 A'},
                  steps=['Calculate equivalent resistance.', 'Calculate total current.', 'Calculate branch currents.'])
    result, client = generate(PARALLEL, value)
    assert result['status'] == 'ok' and client.generate.call_count == 1
    assert result['quality_repair']['method'] == 'deterministic_reference'
    assert any(i['code'] == 'parallel_worked_steps' for i in result['quality_repair']['initial_issues'])
    text = '\n'.join(result['steps'])
    for expression in [r'\frac{6\times 3}{6+3}=2', r'\frac{12}{2}=6', r'\frac{12}{6}=2', r'\frac{12}{3}=4']:
        assert expression in text
    assert '2+4=6' in text
    assert all(value in result['final_answer'] for value in ['2 ohm', '6 A', '2 A', '4 A'])


def test_manual_bubble_sort_array_keeps_all_four_passes():
    question = 'Given the array [5, 2, 8, 1, 3], show the array after each pass of bubble sort in ascending order, using left-to-right comparisons.'
    trace = 'Pass 1: [2, 5, 1, 3, 8]\nPass 2: [2, 1, 3, 5, 8]\nPass 3: [1, 2, 3, 5, 8]\nPass 4: [1, 2, 3, 5, 8]'
    result, client = generate(question, draft(trace, steps=['Compare adjacent items from left to right.']))
    assert result['status'] == 'ok' and result['final_answer'] == trace and client.generate.call_count == 1


def test_manual_sql_count_filter_and_descending_average_remain_executable():
    question = 'Write an SQL query to find departments with more than three employees and display each department name and its average salary, ordered by average salary descending. Assume a table employees(department, salary).'
    query = 'SELECT department, AVG(salary) AS avg_salary FROM employees GROUP BY department HAVING COUNT(*) > 3 ORDER BY avg_salary DESC;'
    result, client = generate(question, draft('```sql\n' + query + '\n```', steps=['Group by department, filter by employee count, then order by average salary descending.']))
    assert result['status'] == 'ok' and client.generate.call_count == 1
    assert result['final_answer'] == '```sql\n' + query + '\n```'
    check = result['task_verification']['checks']['sql']
    assert check['valid'] and not check['semantics_checked']
    assert 'semantics were not independently verified' in result['uncertainty']


def test_failed_genetics_ui_labels_draft_and_reference_separately():
    from streamlit.testing.v1 import AppTest
    result, _ = generate(NUMBERED + ' (e) Explain genetic linkage.', bad_genetics())
    script = 'import json\nfrom ui_components import show_answer\nshow_answer(json.loads(' + repr(json.dumps(result)) + '))'
    app = AppTest.from_string(script).run(timeout=30)
    assert not app.exception
    assert 'Final response' in [s.value for s in app.subheader]
    assert 'Local reference calculation — supported cross only' in [s.value for s in app.subheader]
    assert app.expander[0].label == 'Rejected generated draft — invalid'
    assert any('50%' in item.value for item in app.expander[0].markdown)


def test_older_uncertain_cached_answer_does_not_bypass_the_followup_fix():
    from workflow import run_workflow
    classification = {'subject': 'Biology', 'chapter': 'Genetics and Evolution', 'difficulty': 'Moderate'}
    state = {'workflow_result': {'question': GENETICS, 'classification': classification,
                                'answer': dict(bad_genetics(), status='uncertain'), 'error': None}}
    engine = Mock()
    answer = Mock(return_value={'status': 'ok', 'final_answer': '25%'})
    result = run_workflow(GENETICS, engine, answer, state)
    assert result['answer']['final_answer'] == '25%' and answer.call_count == 1
    engine.classify.assert_not_called()
    assert result['classification'] is classification
    assert run_workflow(GENETICS, engine, answer, state) is result
    assert answer.call_count == 1


def test_truncated_genetics_without_parsed_first_draft_uses_local_repair():
    from ollama_client import OllamaTruncatedError
    client = Mock()
    client.last_generation = {'done_reason': 'length', 'eval_count': 900, 'prompt_eval_count': 805}
    client.generate.side_effect = OllamaTruncatedError('{"concept":"Cross", "steps":["unfinished', client.last_generation)
    result = generate_answer_result(GENETICS, client=client)
    assert result['status'] == 'ok' and client.generate.call_count == 1
    assert result['quality_repair']['method'] == 'deterministic_reference'
    assert result['generation_trace'][0]['issues'][0]['code'] == 'truncated'
    assert result['generation_trace'][0]['metadata']['eval_count'] == 900
    assert '25%' in result['final_answer'] and '| t | Tt | tt |' in result['final_answer']
