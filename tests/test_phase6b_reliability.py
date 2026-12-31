"""Production reliability regressions; no educator approvals or corpus fitting."""
import copy
import json
from pathlib import Path
from unittest.mock import Mock

import pytest

from answer_generator import generate_answer_result
from answer_reliability import content_issues
from answer_verification import check_concepts
from gas_equilibrium import pressure_context,pressure_reference,direction_issues
from sql_verification import extract_query,recover_query_from_response,check_sql
from solution_presentation import prepare_code_blocks
from annotation_data import load_release,ReleaseData,SUBJECTS
from annotation_readiness import balanced_pilot,readiness_reason

REACTION='N2(g) + 3H2(g) ⇌ 2NH3(g)'
SQL_QUESTION='Write an SQL query to find departments with more than three employees and display each department name and average salary, ordered by average salary descending. Assume employees(department, salary).'
QUERY='SELECT department, AVG(salary) AS avg_salary\nFROM employees\nGROUP BY department\nHAVING COUNT(*) > 3\nORDER BY avg_salary DESC;'


def draft(final='A complete explanation.',steps=None,**extra):
    return dict(concept='Educational explanation.',steps=steps or ['State the applicable conditions.'],
                final_answer=final,status='ok',uncertainty='',**extra)


@pytest.mark.parametrize('change,expected',[
    ('compressing the mixture','products'),('reducing the volume','products'),
    ('expanding the mixture','reactants'),('increasing the volume','reactants'),
    ('decompression','reactants'),
    ('adding inert gas at constant volume','unchanged'),
    ('adding inert gas at constant pressure','reactants'),
    ('removing inert gas at constant volume','unchanged'),
    ('removing inert gas at constant pressure','products'),
])
def test_explicit_mechanical_and_inert_gas_conditions(change,expected):
    q=f'For {REACTION}, explain equilibrium after {change} at constant temperature.'
    ref=pressure_reference(q)
    assert ref and ref['expected_shift']==expected
    assert (ref['reactant_gas_moles'],ref['product_gas_moles'])==(4,2)


@pytest.mark.parametrize('reaction,change,expected',[
    ('H2(g) + I2(g) ⇌ 2HI(g)','compression','unchanged'),
    ('CaCO3(s) ⇌ CaO(s) + CO2(g)','compression','reactants'),
    ('N2O4(g) ⇌ 2NO2(g)','compression','reactants'),
    ('N2O4(g) ⇌ 2NO2(g)','adding inert gas at constant pressure','products'),
])
def test_gas_coefficients_exclude_pure_condensed_phases(reaction,change,expected):
    assert pressure_reference(f'{reaction}; equilibrium under {change} at fixed temperature.')['expected_shift']==expected


@pytest.mark.parametrize('suffix',[
    'increase total pressure','add inert gas','increase pressure and decrease pressure',
    'compression and expansion','compression at constant volume',
    'increase pressure by expansion','nonideal compression','adiabatic compression',
    'compression while increasing the temperature',
    'non-isothermal compression','add inert gas not at constant volume',
    'no compression','compression is not performed',
    'compression in an open system',
])
def test_ambiguous_or_conflicting_conditions_are_not_verified(suffix):
    assert pressure_reference(f'{REACTION}; equilibrium at constant temperature: {suffix}.') is None


@pytest.mark.parametrize('reaction',[
    'N2 + 3H2 ⇌ 2NH3','N2(g) + H2(g) ⇌ NH3(g)',
    'NaCl(s) ⇌ Na(aq) + Cl(aq)','Xx2(g) ⇌ 2Xx(g)',
])
def test_invalid_states_formulas_and_balance_abstain(reaction):
    assert pressure_context(f'{reaction}; equilibrium during compression at constant temperature.')['status']=='unsupported'


@pytest.mark.parametrize('claim',[
    'The equilibrium position does not shift.', 'There is no shift.',
    'The equilibrium position remains unchanged.', 'The position does not change.',
    'The equilibrium shifts to reactants.', 'The equilibrium does not shift to products.',
    'The equilibrium shifts towards the side with fewer gas molecules, which is the reactants side.',
    'There is no change in the equilibrium position.',
])
def test_unequal_gas_counts_reject_no_shift_wrong_side_and_negated_correct_side(claim):
    q=f'{REACTION}; equilibrium during isothermal compression. What happens to K?'
    assert direction_issues(q,claim)


@pytest.mark.parametrize('claim',[
    'Compression shifts to products. K remains unchanged.',
    'The equilibrium shifts to products, while K remains unchanged.',
    'The equilibrium does not shift to reactants.',
])
def test_correct_direction_and_k_do_not_confuse_unchanged_k_with_position(claim):
    assert not direction_issues(f'{REACTION}; equilibrium under compression at constant temperature.',claim)


def test_exact_saved_equilibrium_failure_now_requires_mechanical_assumptions():
    q='At constant temperature, does increasing pressure change the equilibrium position and K for N2(g) + 3H2(g) ⇌ 2NH3(g)? Explain.'
    bad=draft('The equilibrium position does not shift. K remains unchanged.')
    assert not check_concepts(q,bad)['valid']
    good=draft('Assuming compression, equilibrium shifts to products. K remains unchanged.')
    assert check_concepts(q,good)['valid']
    client=Mock();client.generate.side_effect=[json.dumps(bad),json.dumps(good)]
    result=generate_answer_result(q,client=client)
    assert client.generate.call_count==2 and result['status']=='ok'
    assert result['quality_repair']['initial_issues']


def test_failed_equilibrium_correction_cannot_claim_verified():
    client=Mock();client.generate.return_value=json.dumps(draft('No shift. K remains unchanged.'))
    result=generate_answer_result(f'{REACTION}; equilibrium during compression at constant temperature.',client=client)
    assert client.generate.call_count==2 and result['status']=='uncertain'
    assert result['verification']['status']=='failed'


def test_conditional_exceptions_are_checked_with_their_own_mechanical_conditions():
    q=f'{REACTION}; equilibrium under compression at constant temperature.'
    assert not direction_issues(q,'Compression shifts to products. If instead expanded, equilibrium shifts to reactants. If gas moles were equal, no shift would occur.')
    assert direction_issues(q,'Compression shifts to products. If instead expanded, equilibrium shifts to products.')


def test_ambiguous_question_cannot_hide_an_unqualified_bad_claim_behind_a_correct_conditional():
    q=f'{REACTION}; equilibrium at constant temperature after increasing total pressure.'
    assert direction_issues(q,'No shift occurs. Assuming compression, equilibrium shifts to products.')
    assert not direction_issues(q,'Assume compression throughout this answer. The equilibrium shifts to products. K remains unchanged.')
    assert direction_issues(q,'Under compression, equilibrium shifts to products. Under addition of inert gas at constant volume, no shift occurs. There is no shift in equilibrium.')


def test_inert_gas_does_not_require_an_unrequested_k_answer():
    q=f'{REACTION}; explain equilibrium after adding inert gas at constant volume and constant temperature.'
    assert check_concepts(q,draft('There is no shift because reactant partial pressures are unchanged.'))['valid']


def test_right_shift_cannot_mask_wrong_pressure_mechanics_or_invented_composition():
    q=f'{REACTION}; explain equilibrium under isothermal compression.'
    bad='Compression shifts to products. This is because total pressure remains constant. The partial pressure of N2 is 1/4 of total pressure.'
    codes={i['code'] for i in direction_issues(q,bad)}
    assert {'equilibrium_mechanics','unsupported_equilibrium_composition'}<=codes
    good='Compression raises gas partial pressures uniformly before reaction occurs. Q initially decreases; equilibrium shifts to products. K remains unchanged.'
    assert not direction_issues(q,good)
    ref=pressure_reference(q)
    assert ref['initial_reaction_quotient_change']=='decreased'
    assert any(i['code']=='unsupported_equilibrium_composition' for i in direction_issues(q+' The mixture is initially at equilibrium.','The partial pressure of N2 is 1/4 of total pressure.'))


def test_initial_quotient_change_is_distinct_from_reaction_returning_to_equilibrium():
    q=f'{REACTION}; explain equilibrium and K during compression at fixed temperature.'
    assert any(i['code']=='equilibrium_quotient' for i in direction_issues(q,'Q will increase. Equilibrium shifts to products. K remains unchanged.'))
    assert not direction_issues(q,'Q initially decreases. As the reaction proceeds, Q increases back to K. Equilibrium shifts to products. K remains unchanged.')
    q='H2(g) + I2(g) ⇌ 2HI(g); explain equilibrium during compression at fixed temperature.'
    assert any(i['code']=='equilibrium_quotient' for i in direction_issues(q,'The reaction quotient increases.'))


def test_persistent_wrong_quotient_reasoning_is_uncertain_despite_correct_final_shift():
    client=Mock();client.generate.return_value=json.dumps(draft('Compression shifts to products. K remains unchanged.',steps=['Q will increase.']))
    result=generate_answer_result(f'{REACTION}; explain equilibrium and K during compression at fixed temperature.',client=client)
    assert client.generate.call_count==2 and result['status']=='uncertain' and result['verification']['status']=='failed'
    assert any(i['code']=='equilibrium_quotient' for i in result['verification']['issues'])
    assert 'Q will increase' in ' '.join(result['rejected_draft']['steps'])
    assert 'Q will increase' not in ' '.join(result['steps'])


def test_failed_ambiguous_pressure_draft_is_separate_from_final_clarification():
    q=f'{REACTION}; explain equilibrium and K after increasing pressure at constant temperature.'
    client=Mock();client.generate.return_value=json.dumps(draft('There is no shift. K remains unchanged.'))
    result=generate_answer_result(q,client=client)
    assert result['status']=='uncertain' and client.generate.call_count==2
    assert 'no shift' in result['rejected_draft']['final_answer']
    assert 'no shift' not in result['final_answer']
    assert 'Specify whether pressure changes' in result['final_answer']


def test_explicit_illustration_and_heterogeneous_pressure_buffer_are_not_rejected():
    q=f'{REACTION}; explain equilibrium under compression at fixed temperature.'
    assert not direction_issues(q,'For an illustrative assumed initial feed, the partial pressure of N2 is 1/4 of total pressure. Compression shifts to products.')
    q='CaCO3(s) ⇌ CaO(s) + CO2(g); explain equilibrium under compression at fixed temperature.'
    assert not direction_issues(q,'At the new equilibrium total pressure remains constant while both solids coexist. Compression shifts to reactants.')


def test_temperature_exception_is_not_a_false_claim_about_the_fixed_temperature_case():
    q=f'{REACTION}; explain equilibrium and K under compression at fixed temperature.'
    good=draft('Compression shifts to products. K remains unchanged here. K changes when temperature changes.')
    assert check_concepts(q,good)['valid']
    bad=draft('Compression shifts to products. K is not constant under this compression.')
    assert not check_concepts(q,bad)['valid']
    assert not check_concepts(q,draft('Compression shifts to products. K changes when temperature is constant.'))['valid']


def test_separate_catalyst_claim_and_k_only_question_do_not_invent_a_pressure_perturbation():
    q=f'{REACTION}; explain equilibrium under compression at fixed temperature.'
    assert not direction_issues(q,'Compression shifts to products. A catalyst does not shift equilibrium.')
    assert pressure_context(f'{REACTION}; how does K depend on temperature at fixed temperature?')['status']=='unsupported'


def test_inert_gas_constant_pressure_expansion_and_conditional_explanation():
    q=f'{REACTION}; equilibrium after adding inert gas at constant pressure and temperature, expanding the volume.'
    assert pressure_reference(q)['expected_shift']=='reactants'
    q=f'{REACTION}; explain equilibrium after adding inert gas at constant temperature.'
    correct='At constant volume, there is no shift. At constant pressure the mixture expands and equilibrium shifts to reactants.'
    assert not direction_issues(q,correct)
    assert direction_issues(q,correct.replace('reactants','products'))


@pytest.mark.parametrize('wrapper',[
    '{query}', 'sql_code_format\n{query}', 'SQL query:\n{query}',
    '```sql\n{query}\n```', '```SQL\n{query}', '```\n{query}\n```',
    'Here is the query:\n{query}\nThis groups departments.',
])
def test_sql_format_recovery_preserves_every_query_token(wrapper):
    text=wrapper.format(query=QUERY)
    assert extract_query(text)==QUERY
    answer=draft(text);prepare_code_blocks(answer,SQL_QUESTION)
    assert '```sql\n'+QUERY+'\n```' in answer['final_answer']
    assert answer['final_answer'].count('```')==2
    assert check_sql(SQL_QUESTION,answer['final_answer'])['valid']


@pytest.mark.parametrize('query',[
    'SELECT name FROM Students WHERE marks >= 80;',
    'SELECT a.name, b.name FROM Students AS a JOIN Students AS b ON a.marks=b.marks;',
    QUERY,
    "SELECT '; SELECT DROP' AS literal, department FROM employees;",
    'WITH totals AS (SELECT department, AVG(salary) AS salary FROM employees GROUP BY department) SELECT * FROM totals;',
])
def test_select_join_grouping_literals_and_ctes_are_preserved(query):
    answer=draft('SQL query:\n'+query)
    prepare_code_blocks(answer,'Write an SQL query.')
    assert extract_query(answer['final_answer'])==query


def test_sql_formatting_preserves_other_multipart_results_and_explanations():
    answer=draft('SQL query:\n'+QUERY+'\nThe average is 7 and the second requested result is 12.')
    prepare_code_blocks(answer,SQL_QUESTION)
    assert 'The average is 7 and the second requested result is 12.' in answer['final_answer']
    assert extract_query(answer['final_answer'])==QUERY


def test_double_escaped_sql_separators_preserve_backslashes_inside_literals():
    from sql_verification import normalize_sql_whitespace
    query="SELECT 'literal\\nvalue' AS value, department\nFROM employees;"
    escaped="sql_code_format\\nSELECT 'literal\\nvalue' AS value, department\\nFROM employees;"
    answer=draft(escaped);prepare_code_blocks(answer,SQL_QUESTION)
    assert extract_query(answer['final_answer'])==query
    assert "'literal\\nvalue'" in answer['final_answer']
    assert normalize_sql_whitespace("Here's the query:\\n"+query)=="Here's the query:\n"+query
    commented="SELECT department FROM employees; -- don't interpret \\n as a new SQL statement"
    assert normalize_sql_whitespace(commented)==commented


def test_saved_live_sql_correction_is_formatted_without_losing_query():
    bad=draft('$$\\text{SELECT department FROM$$')
    corrected=draft('sql_code_format\\n'+QUERY.replace('\n','\\n'))
    client=Mock();client.generate.side_effect=[json.dumps(bad),json.dumps(corrected)]
    result=generate_answer_result(SQL_QUESTION,client=client)
    assert client.generate.call_count==2 and result['status']=='ok'
    assert extract_query(result['final_answer'])==QUERY
    assert not result['presentation_validation']['issues']


@pytest.mark.parametrize('text',[
    '$$\\text{SELECT department, AVG(salary) FROM employees GROUP BY department HAVING COUNT(*) > 3$$',
    '$\\text{SELECT department, AVG(salary) \\text{FROM} \\text{employees} \\text{GROUP BY} department \\text{HAVING COUNT(*) > 3}}$',
])
def test_malformed_math_sql_wrappers_recover_only_with_safe_fixture_validation(text):
    client=Mock();client.generate.return_value=json.dumps(draft(text))
    result=generate_answer_result(SQL_QUESTION,client=client)
    assert client.generate.call_count==1 and result['status']=='ok'
    assert check_sql(SQL_QUESTION,result['final_answer'])['valid']
    assert not result['task_verification']['checks']['sql']['semantics_checked']


def test_math_sql_wrapper_recovery_preserves_quoted_backslashes_and_refuses_unsafe_or_unknown_sql():
    from sql_verification import recover_math_query
    query="SELECT '\\text{literal}' AS value, department FROM employees;"
    assert recover_math_query('$\\text{'+query+'}$',SQL_QUESTION)==query
    assert recover_math_query('$\\text{SELECT department FROM}$',SQL_QUESTION) is None
    assert recover_math_query('$\\text{SELECT * FROM unknown_table}$','Write SQL for unknown_table.') is None
    assert recover_math_query('$\\text{SELECT * FROM employees; DROP TABLE employees;}$',SQL_QUESTION) is None


@pytest.mark.parametrize('text',[
    'SELECT name FROM Students; DROP TABLE Students;',
    'SELECT name FROM Students; SELECT marks FROM Students;',
    '```sql\nSELECT name FROM Students;\n```\n```sql\nSELECT marks FROM Students;\n```',
    '```sql\nSELECT name FROM Students;\n```\n```sql\nDROP TABLE Students;\n```',
    '```sql\nSELECT name FROM Students;\n```\nDROP TABLE Students;',
])
def test_multiple_statements_are_not_laundered_as_one_safe_select(text):
    assert extract_query(text) is None


def test_malformed_json_recovery_requires_complete_json_string():
    raw='{"final_answer":'+json.dumps(QUERY)+', "steps": ['
    assert recover_query_from_response(raw)==QUERY
    assert recover_query_from_response('{"final_answer":"SELECT name FROM Students;') is None


@pytest.mark.parametrize('second',["not JSON",'offline'])
def test_failed_correction_preserves_complete_query_from_malformed_response(second):
    from ollama_client import OllamaError
    first='{"final_answer":'+json.dumps(QUERY)+', "steps": ['
    client=Mock();client.generate.side_effect=[first,OllamaError('offline') if second=='offline' else second]
    result=generate_answer_result(SQL_QUESTION,client=client)
    assert client.generate.call_count==2 and result['status']=='uncertain'
    assert QUERY in result['final_answer'] and result['verification']['status']=='failed'
    assert result['generation_trace'][0]['response']==first


def test_correction_that_drops_query_retains_the_previous_query_as_a_draft():
    client=Mock();first=draft(QUERY,steps=['The total is $1+1=3$.'])
    client.generate.side_effect=[json.dumps(first),json.dumps(draft('Group the employees.'))]
    result=generate_answer_result(SQL_QUESTION,client=client)
    assert QUERY in result['final_answer'] and result['status']=='uncertain'
    assert any(i['code']=='sql_retained_draft' for i in result['verification']['issues'])


def test_query_originally_found_only_in_steps_survives_a_failed_correction():
    client=Mock();first=draft('See the worked query.',steps=[QUERY,'The arithmetic is $1+1=3$.'])
    client.generate.side_effect=[json.dumps(first),json.dumps(draft('Group the employees.'))]
    result=generate_answer_result(SQL_QUESTION,client=client)
    assert QUERY in result['final_answer'] and result['status']=='uncertain'
    assert any(i['code']=='sql_retained_draft' for i in result['verification']['issues'])


def test_valid_json_repetition_gets_one_bounded_correction():
    sentence='A repeated explanation without any additional information about the scientific concept.'
    bad=draft(' '.join([sentence]*4));good=draft('Water is composed of hydrogen and oxygen.')
    client=Mock();client.generate.side_effect=[json.dumps(bad),json.dumps(good)]
    result=generate_answer_result('Explain the composition of water.',client=client)
    assert client.generate.call_count==2 and result['status']=='ok'
    assert any(i['code']=='repetitive_answer' for i in result['quality_repair']['initial_issues'])


def test_persistent_repetition_is_kept_as_rejected_draft():
    repeated='This repeated explanation adds no new information about the requested scientific concept. '*4
    client=Mock();client.generate.return_value=json.dumps(draft(repeated))
    result=generate_answer_result('Explain the composition of water.',client=client)
    assert client.generate.call_count==2 and result['status']=='uncertain'
    assert result['verification']['status']=='failed' and repeated.strip() in result['rejected_draft']['final_answer']
    assert repeated.strip() not in result['final_answer']


def test_two_malformed_or_truncated_responses_return_clear_uncertainty():
    from ollama_client import OllamaTruncatedError
    client=Mock();client.generate.side_effect=[OllamaTruncatedError('{"concept":',{'done_reason':'length'}),'malformed']
    result=generate_answer_result('Explain the composition of water.',client=client)
    assert client.generate.call_count==2 and result['status']=='uncertain'
    assert result['verification']['status']=='failed' and result['generation_trace'][0]['issues'][0]['code']=='truncated'


def test_legitimate_punnett_sorting_and_fenced_code_do_not_trigger_loop_detection():
    answer=draft('Pass 1: [1,2,3]\nPass 2: [1,2,3]',steps=['TT, Tt, Tt, tt.'])
    assert not content_issues(answer)
    answer['final_answer']='```python\n'+('print("same repeated words in a code example")\n'*5)+'```'
    assert not content_issues(answer)


def test_actual_balanced_pilot_fails_closed_without_producing_a_partial_training_cohort():
    rows,report=balanced_pilot(load_release())
    assert rows==[] and report['selected']==0 and report['gold_labels_created']==0
    assert report['eligible_complete_items']=={'Biology':442,'Chemistry':0,'Computer Science':0,'Mathematics':0,'Physics':0}
    assert report['eligible_unique_families']['Biology']==345


def test_balanced_pilot_selection_on_synthetic_complete_provenance_preserves_unverified_labels():
    real=load_release();source=copy.deepcopy(next(r for r in real.records.values() if not readiness_reason(r)))
    records={}
    for subject in SUBJECTS:
        for i in range(22):
            row=copy.deepcopy(source);key=f'SYNTHETIC_{subject}_{i}'
            row.update(question_id=key,question=key,subject=subject,family_group_id=key,leakage_group_id=key)
            records[key]=row
    data=ReleaseData(records,real.taxonomy,'synthetic_only','test_only')
    rows,report=balanced_pilot(data)
    assert len(rows)==100 and len({r['family_group_id'] for r in rows})==100
    assert all(sum(r['subject']==s for r in rows)==20 for s in SUBJECTS)
    assert all(r['verification_status']==source['verification_status'] and r.get('gold')==source.get('gold') for r in rows)
    assert [r['question_id'] for r in rows]==[r['question_id'] for r in balanced_pilot(data)[0]]


def test_protected_and_missing_provenance_candidates_are_never_selected():
    real=load_release();row=copy.deepcopy(next(r for r in real.records.values() if not readiness_reason(r)))
    row['protected_reasons']=['test'];assert readiness_reason(row)=='protected'
    row['protected_reasons']=[];row['license_metadata']={}
    assert readiness_reason(row)=='source_or_license_evidence_missing'
