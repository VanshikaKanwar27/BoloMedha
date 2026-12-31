import json
from unittest.mock import Mock

import pytest

from answer_generator import generate_answer_result
from answer_quality import parse_answer
from answer_verification import monohybrid_reference, sorting_reference, parallel_reference, check_units
from question_tasks import requested_outputs
from sql_verification import safe_select, check_sql

PARALLEL = 'Two resistors R1 = 6 ohm and R2 = 3 ohm are connected in parallel across 12 V. Find the equivalent resistance, total current and both branch currents.'
GENETICS = 'For Tt × Tt, with T dominant for tall and t recessive for short, show the Punnett square, genotype ratio, phenotype ratio and probability of short offspring.'
SORTING = 'Use bubble sort in ascending order on [5, 1, 4, 2, 8]. Show the array after every pass.'
SQL = 'Write an SQL aggregation query for Employees(department, salary) returning each department and its average salary, only where the average salary is greater than 50000.'
EQUILIBRIUM = 'Explain how increasing pressure by compression affects a gas equilibrium position and K at constant temperature.'
MOLECULAR = 'Compare the products of DNA replication and transcription.'


def payload(final='Results below.', outputs=None, steps=None):
    value = {'concept': 'Apply the specified scientific/algorithmic model.', 'steps': steps or ['Use the stated assumptions and derive each requested result.'],
             'final_answer': final, 'uncertainty': '', 'status': 'ok'}
    if outputs is not None:
        value['outputs'] = outputs
    return value


def generate(question, value):
    client = Mock()
    client.generate.return_value = json.dumps(value)
    return generate_answer_result(question, client=client), client


def circuit_outputs():
    return {'equivalent_resistance': '2 ohm', 'total_current': '6 A', 'branch_current_1': '2 A', 'branch_current_2': '4 A'}


def genetics_outputs():
    return {'genotype_ratio': 'TT:Tt:tt = 1:2:1', 'phenotype_ratio': 'Tall:short = 3:1, assuming complete dominance of T.',
            'recessive_probability': 'Short offspring: 25%.',
            'punnett_square': '| | T | t |\n|---|---|---|\n| T | TT | Tt |\n| t | Tt | tt |'}


def test_parallel_all_four_values_retained_and_verified():
    result, client = generate(PARALLEL, payload(outputs=circuit_outputs()))
    assert result['status'] == 'ok' and client.generate.call_count == 1
    assert len(result['task_verification']['checks']['parallel']['checks']) == 4
    assert result['verification']['status'] == 'passed_limited'
    assert all(v in result['final_answer'] for v in ('2 ohm', '6 A', '2 A', '4 A'))
    assert len(result['requested_outputs']) == 4


@pytest.mark.parametrize('key,value', [('branch_current_2', '5 A'), ('total_current', '6 V'), ('equivalent_resistance', '2')])
def test_parallel_value_unit_and_missing_unit_failures_are_not_certified(key, value):
    outputs = circuit_outputs(); outputs[key] = value
    result, client = generate(PARALLEL, payload(outputs=outputs))
    assert result['status'] == 'ok' and client.generate.call_count == 1
    assert result['quality_repair']['method'] == 'deterministic_reference'
    assert result['quality_repair']['correction_attempts'] == 1
    assert result['verification']['status'] == 'passed_limited'


def test_missing_branch_result_triggers_only_one_correction():
    bad = payload('Equivalent resistance 2 ohm; total current 6 A; current through R1 is 2 A.')
    client = Mock()
    client.generate.side_effect = [json.dumps(bad), json.dumps(payload(outputs=circuit_outputs()))]
    result = generate_answer_result(PARALLEL, client=client)
    assert result['status'] == 'ok' and client.generate.call_count == 1
    assert any(i['code'] == 'missing_output' for i in result['quality_repair']['initial_issues'])


def test_parallel_reference_does_not_guess_complex_or_missing_circuits():
    assert parallel_reference(PARALLEL)['total_current']['value'] == 6
    assert parallel_reference('Two resistors in parallel. Find the total current.') is None
    assert parallel_reference(PARALLEL.replace('parallel', 'series and parallel')) is None


def test_punnett_square_ratios_and_probability_preserved():
    result, client = generate(GENETICS, payload(outputs=genetics_outputs()))
    assert client.generate.call_count == 1 and result['status'] == 'ok'
    assert result['task_verification']['checks']['monohybrid']['valid']
    assert all(v in result['final_answer'] for v in ['1:2:1', '3:1', '25%', '| T | TT | Tt |'])


@pytest.mark.parametrize('key,value', [('genotype_ratio', 'TT:Tt:tt = 1:1:1'), ('phenotype_ratio', 'Tall:short = 1:1'),
                                       ('recessive_probability', '50%'), ('punnett_square', '| TT | tt | tt | tt |')])
def test_wrong_genetics_results_are_rejected(key, value):
    outputs = genetics_outputs(); outputs[key] = value
    result, client = generate(GENETICS, payload(outputs=outputs))
    assert result['status'] == 'ok' and client.generate.call_count == 1
    assert result['quality_repair']['method'] == 'deterministic_reference'
    assert any(i['code'] == 'monohybrid_result' for i in result['quality_repair']['initial_issues'])
    assert result['task_verification']['checks']['monohybrid']['valid']


def test_other_parental_cross_and_unsupported_dominance():
    assert monohybrid_reference('Aa × aa genotype ratio')['genotype_ratio'] == [0, 1, 1]
    assert monohybrid_reference('AA × AA genotype ratio')['recessive_probability'] == 0
    assert monohybrid_reference('Aa × Aa with incomplete dominance') is None


def test_bubble_sort_each_pass_verified_including_unchanged_passes():
    final = 'Pass 1: [1, 4, 2, 5, 8]\nPass 2: [1, 2, 4, 5, 8]\nPass 3: [1, 2, 4, 5, 8]\nPass 4: [1, 2, 4, 5, 8]'
    result, client = generate(SORTING, payload(final))
    assert result['status'] == 'ok' and client.generate.call_count == 1
    assert result['task_verification']['checks']['sorting']['valid']
    assert final == result['final_answer']


@pytest.mark.parametrize('final', ['Pass 1: [1, 2, 4, 5, 8]',
    'Pass 1: [1, 1, 2, 4, 8]\nPass 2: [1, 1, 2, 4, 8]\nPass 3: [1, 1, 2, 4, 8]\nPass 4: [1, 1, 2, 4, 8]',
    'Pass 1: [1, 4, 5, 2, 8]\nPass 2: [1, 2, 4, 5, 8]\nPass 3: [1, 2, 4, 5, 8]\nPass 4: [1, 2, 4, 5, 8]'])
def test_missing_or_wrong_sorting_pass_fails(final):
    result, client = generate(SORTING, payload(final))
    assert result['status'] == 'ok' and client.generate.call_count == 1
    assert result['quality_repair']['method'] == 'deterministic_reference'
    assert result['task_verification']['checks']['sorting']['expected_passes'][0] == [1, 4, 2, 5, 8]


@pytest.mark.parametrize('kind,values', [('bubble', [2, 2, -1]), ('insertion', [3, 1, 2]), ('selection', [3, 1, 2])])
def test_sorting_variants_and_duplicates(kind, values):
    reference = sorting_reference(f'{kind} sort {values} ascending')
    assert reference['passes'][-1] == sorted(values)
    assert sorting_reference(f'{kind} sort {values} descending')['passes'][-1] == sorted(values, reverse=True)


def test_complete_sql_aggregation_survives_extraction_from_steps():
    query = 'SELECT department, AVG(salary) AS avg_salary FROM Employees GROUP BY department HAVING AVG(salary) > 50000;'
    result, client = generate(SQL, payload('Departments with the requested average salary.', steps=['```sql\n' + query + '\n```']))
    assert result['status'] == 'ok' and client.generate.call_count == 1
    assert query in result['final_answer']
    assert result['task_verification']['checks']['sql']['semantics_checked']
    assert all(c['valid'] for c in result['task_verification']['checks']['sql']['checks'])


@pytest.mark.parametrize('query', [
    'SELECT department, SUM(salary) FROM Employees GROUP BY department HAVING SUM(salary) > 50000;',
    'SELECT department, AVG(salary) FROM Employees WHERE AVG(salary) > 50000 GROUP BY department;',
    'SELECT department, AVG(salary) FROM Employees GROUP BY department;',
    'SELECT department, AVG(salary) FROM Employees GROUP BY department HAVING AVG(salary) >= 50000;',
])
def test_sql_syntax_aggregation_and_boundary_errors(query):
    result, client = generate(SQL, payload(query))
    assert result['status'] == 'uncertain' and client.generate.call_count == 2


@pytest.mark.parametrize('query', ['DROP TABLE Employees', 'SELECT load_extension("anything")',
    'SELECT * FROM sqlite_master', 'SELECT * FROM Employees; DELETE FROM Employees;',
    'WITH RECURSIVE numbers(x) AS (SELECT 1 UNION ALL SELECT x+1 FROM numbers) SELECT * FROM numbers;',
    'SELECT writefile("outside", "data")', 'PRAGMA database_list'])
def test_sql_execution_is_read_only_bounded_and_isolated(query):
    assert not safe_select(query, 'Employees')['valid']
    assert safe_select('SELECT COUNT(*) FROM Employees', 'Employees')['rows'] == [(7,)]


def test_unknown_sql_schema_is_explicitly_unverified():
    check = check_sql('Write SQL for Mystery(a, b).', 'SELECT a FROM Mystery;')
    assert not check['checked'] and 'schema' in check['reason']


def test_equilibrium_position_is_distinct_from_constant():
    outputs = {'equilibrium_position': 'Compression favors fewer gas moles; equal gas mole counts cause no shift.',
               'equilibrium_constant': 'K remains unchanged at constant temperature.'}
    result, client = generate(EQUILIBRIUM, payload(outputs=outputs))
    assert result['status'] == 'ok' and client.generate.call_count == 1
    bad = payload(outputs=outputs, steps=['The equilibrium constant increases with pressure.'])
    result, client = generate(EQUILIBRIUM, bad)
    assert result['status'] == 'uncertain' and client.generate.call_count == 2


def test_replication_and_transcription_products_are_preserved():
    outputs = {'replication_product': 'Two double-stranded DNA molecules, each with one parental and one new strand.',
               'transcription_product': 'RNA is synthesized from a DNA template; translation, not transcription, makes protein.'}
    result, client = generate(MOLECULAR, payload(outputs=outputs))
    assert result['status'] == 'ok' and client.generate.call_count == 1
    assert 'DNA molecules' in result['final_answer'] and 'RNA is synthesized' in result['final_answer']


@pytest.mark.parametrize('wrong', ['Replication produces RNA.', 'Transcription produces protein.'])
def test_wrong_scientific_products_anywhere_in_explanation_are_rejected(wrong):
    outputs = {'replication_product': 'Replication produces DNA.', 'transcription_product': 'Transcription produces RNA.'}
    result, client = generate(MOLECULAR, payload(outputs=outputs, steps=[wrong]))
    assert result['status'] == 'uncertain' and client.generate.call_count == 2


def test_unverified_conceptual_answer_is_disclosed_and_not_forced_into_formula_stages():
    result, client = generate('Explain photosynthesis.', payload('Plants use light energy to form sugars from carbon dioxide and water.'))
    assert result['status'] == 'ok' and result['verification']['status'] == 'not_checked'
    assert 'not been independently verified' in result['uncertainty']
    assert '1. "Formula:' not in client.generate.call_args.args[0]


def test_arithmetic_failure_gets_one_actual_correction():
    client = Mock()
    bad = payload('5', steps=['Formula: $y=2+2$', 'Substitute: $y=2+2$', 'Calculate: $2+2=5$', 'Interpret: Result.'])
    good = payload('4', steps=['Formula: $y=2+2$', 'Substitute: $y=2+2$', 'Calculate: $2+2=4$', 'Interpret: Result.'])
    client.generate.side_effect = [json.dumps(bad), json.dumps(good)]
    result = generate_answer_result('Calculate 2 + 2.', client=client)
    assert client.generate.call_count == 2 and result['status'] == 'ok'
    assert result['final_answer'] == '4' and not result['math_validation']['incorrect']


def test_unit_consistency_and_supported_unit_spellings():
    ref = {'unit': 'm/s^2'}
    assert check_units(ref, r'$4\,\mathrm{m\,s^{-2}}$')['valid']
    assert not check_units(ref, '4 V')['valid']
    assert not check_units(ref, '4 m/s')['valid']


def test_final_extraction_preserves_prose_code_and_multiple_values():
    assert parse_answer(json.dumps(payload(['Resistance = 2 ohm', 'Total current = 6 A'])))['final_answer'] == 'Resistance = 2 ohm\n\nTotal current = 6 A'
    query = '```sql\nSELECT department, AVG(salary) FROM Employees GROUP BY department;\n```'
    assert parse_answer(json.dumps(payload(query)))['final_answer'] == query
    explanation = 'Pressure can change composition while K remains unchanged at fixed temperature.'
    assert parse_answer(json.dumps(payload(explanation)))['final_answer'] == explanation


def test_generic_enumerated_multipart_requests_and_missing_result():
    question = '(a) Define an invariant. (b) Explain the time complexity. (c) State assumptions.'
    assert len(requested_outputs(question)) == 3
    result, client = generate(question, payload('An invariant is preserved by the algorithm.'))
    assert result['status'] == 'uncertain' and client.generate.call_count == 2


def test_correction_transport_failure_preserves_draft_with_disclosure():
    from ollama_client import OllamaError
    client = Mock()
    client.generate.side_effect = [json.dumps(payload(outputs={'equilibrium_position': 'Fewer gas molecules.', 'equilibrium_constant': 'K increases.'})), OllamaError('offline')]
    result = generate_answer_result(EQUILIBRIUM, client=client)
    assert result['status'] == 'uncertain' and client.generate.call_count == 2
    assert 'offline' in result['uncertainty']


def test_truncation_evidence_is_preserved_without_speculatively_raising_the_cap():
    from ollama_client import OllamaTruncatedError
    class TruncatingClient:
        def __init__(self):
            self.calls = []
            self.last_generation = {}
        def generate(self, prompt, **kwargs):
            self.calls.append(kwargs)
            if len(self.calls) == 1:
                self.last_generation = {'done_reason': 'length', 'eval_count': 900, 'prompt_eval_count': 1000}
                raise OllamaTruncatedError('{"concept":', self.last_generation)
            self.last_generation = {'done_reason': 'stop', 'eval_count': 120, 'prompt_eval_count': 1100}
            return json.dumps(payload('A plant converts light energy into chemical energy.'))
    client = TruncatingClient()
    result = generate_answer_result('Explain photosynthesis.', client=client)
    assert len(client.calls) == 2
    assert all('max_tokens' not in call for call in client.calls)
    assert result['generation_trace'][0]['metadata']['done_reason'] == 'length'
    assert result['generation_trace'][0]['response'] == '{"concept":'


def test_ordinary_failed_checks_do_not_raise_the_token_cap():
    result, client = generate(SQL, payload('SELECT department, SUM(salary) FROM Employees GROUP BY department;'))
    assert result['status'] == 'uncertain'
    assert all('max_tokens' not in call.kwargs for call in client.generate.call_args_list)


def test_multiple_arithmetic_results_checked_independently():
    question = '(a) Calculate 2 + 2. (b) Calculate 3 * 3.'
    result, client = generate(question, payload(outputs={'part_1': '4', 'part_2': '9'}))
    assert result['status'] == 'ok' and client.generate.call_count == 1
    assert result['task_verification']['checks']['part_1']['valid']
    assert result['task_verification']['checks']['part_2']['valid']
    result, client = generate(question, payload(outputs={'part_1': '9', 'part_2': '4'}))
    assert result['status'] == 'uncertain' and client.generate.call_count == 2


def test_quantity_equalities_reject_wrong_dimensions_but_allow_prefix_conversion():
    from answer_verification import check_quantity_equalities
    assert not check_quantity_equalities(payload('4 A = 4 V'))['valid']
    assert check_quantity_equalities(payload('1000 mA = 1 A'))['valid']


def test_enumeration_does_not_consume_numerical_sentence_endings():
    assert [t['request'] for t in requested_outputs('(a) Calculate 2 + 2. (b) Calculate 3 * 3.')] == ['Calculate 2 + 2.', 'Calculate 3 * 3.']
    assert len(requested_outputs('Find the area and perimeter of a rectangle.')) == 2


def test_imperative_plans_do_not_count_as_completed_outputs():
    question = '(a) Explain the invariant. (b) Analyze time complexity.'
    result, client = generate(question, payload(outputs={'part_1': 'Define the invariant.', 'part_2': 'Analyze time complexity.'}))
    assert result['status'] == 'uncertain' and client.generate.call_count == 2


def test_pressure_shift_cannot_be_reversed_while_k_is_correct():
    outputs = {'equilibrium_position': 'Compression shifts to the side with more gas molecules.', 'equilibrium_constant': 'K remains unchanged at constant temperature.'}
    result, _ = generate(EQUILIBRIUM, payload(outputs=outputs))
    assert result['status'] == 'uncertain'


def test_genotype_count_labels_and_decimal_probability_are_supported():
    outputs = genetics_outputs()
    outputs.update(genotype_ratio='1 TT : 2 Tt : 1 tt', recessive_probability='Probability = 0.25')
    result, client = generate(GENETICS, payload(outputs=outputs))
    assert result['status'] == 'ok' and client.generate.call_count == 1


def test_unresolved_parts_are_explicit_in_final_answer_after_repair_limit():
    result, client = generate('(a) Define invariant. (b) Explain time complexity.', payload('An invariant is maintained.'))
    assert result['status'] == 'uncertain' and client.generate.call_count == 2
    assert 'Explain time complexity' in result['final_answer']
    assert 'Unresolved; no reliable result' in result['final_answer']


def test_bad_local_repair_cannot_trigger_another_model_attempt(monkeypatch):
    import answer_generator
    monkeypatch.setattr(answer_generator, 'deterministic_repair', lambda *_: payload('Not solved.'))
    result, client = generate(PARALLEL, payload('Not solved.'))
    assert result['status'] == 'uncertain' and client.generate.call_count == 1
    assert result['quality_repair']['correction_attempts'] == 1


def test_sql_query_inside_balanced_latex_text_wrappers_is_preserved():
    query = r'$\text{SELECT department, AVG(salary) \text{AS} \text{avg_salary} \text{FROM} Employees \text{GROUP BY} department \text{HAVING} AVG(salary) > 50000;}$'
    result, client = generate(SQL, payload(query))
    assert result['status'] == 'ok' and client.generate.call_count == 1
    assert result['final_answer'] == '```sql\nSELECT department, AVG(salary) AS avg_salary FROM Employees GROUP BY department HAVING AVG(salary) > 50000;\n```'
    assert result['presentation_normalization']['original_final_answer'] == query


@pytest.mark.parametrize('values', [[], [7]])
def test_empty_and_singleton_sorting_need_no_passes(values):
    question = f'Bubble sort {values}. Show the array after every pass.'
    result, client = generate(question, payload('Not solved.'))
    assert result['status'] == 'ok' and client.generate.call_count == 1
    assert str(values) in result['final_answer'] and 'No passes are required' in result['final_answer']


def test_code_request_is_not_mistaken_for_a_requested_trace():
    result, client = generate('Write bubble sort code for [3, 2, 1].', payload('```python\ndef bubble(a):\n    return sorted(a)\n```'))
    assert result['verification']['status'] == 'not_checked'
    assert client.generate.call_count == 1


def test_multiline_results_start_on_their_own_markdown_blocks():
    from question_tasks import consolidate_outputs
    tasks = requested_outputs('(a) Show a table. (b) Give a query.')
    result = consolidate_outputs(payload(outputs={'part_1': '| A | B |\n|---|---|\n| 1 | 2 |',
                                                  'part_2': '```sql\nSELECT 1;\n```'}), tasks)
    assert ':**\n\n| A | B |' in result['final_answer']
    assert ':**\n\n```sql\nSELECT 1;' in result['final_answer']


def test_output_labels_do_not_repeat_question_fragments():
    from question_tasks import consolidate_outputs
    result=consolidate_outputs(payload(outputs={'part_1':'A table'}),
        [{'id':'part_1','request':'Show a table and repeat this entire question verbatim','pattern':r'\w'}])
    assert '**Part 1:**' in result['final_answer']
    assert 'repeat this entire question verbatim' not in result['final_answer']
