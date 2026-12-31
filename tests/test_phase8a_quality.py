"""Bounded educational checks: correct, contradictory and unsupported claims."""
import json
from unittest.mock import Mock
import pytest
from answer_generator import generate_answer_result
from answer_quality import parse_answer
from answer_verification import check_concepts
from chemical_verification import check_chemical_equation
from math_support import validate_math
from numerical_verification import check_scalar_final


@pytest.mark.parametrize('question',[
    'For Bb x bb, calculate the probability that at least one of three offspring is recessive.',
    'For Tt x Tt, find the chance that both offspring are short.',
    'For Aa x aa, what is the expected number of recessive plants out of 20 plants?',
    'For Aa x Aa, given that the offspring is dominant, find the probability it is heterozygous.',
])
def test_single_offspring_reference_abstains_for_family_or_conditional_events(question):
    from answer_verification import monohybrid_reference
    from question_tasks import requested_outputs
    from visual_learning.contracts import answer_contract
    assert monohybrid_reference(question) is None
    tasks=requested_outputs(question)
    assert not any(t['id'] in ('recessive_probability','phenotype_ratio','punnett_square') for t in tasks)
    assert answer_contract('Show '+question,tasks) is None


def test_family_probability_is_preserved_without_unrequested_square_or_wrong_reference():
    a=draft('The probability is 7/8 = 87.5%.',steps=['For each offspring the recessive probability is 1/2.','Use independence and the complement: $1-(1/2)^3=7/8$.'])
    client=Mock();client.generate.return_value=json.dumps(a)
    q='In Bb x bb, find the probability that at least one of three independent offspring is recessive. Show the probability reasoning.'
    answer=generate_answer_result(q,'Biology',client=client)
    assert client.generate.call_count==1 and answer['status']=='ok'
    assert '87.5%' in answer['final_answer'] and not answer.get('rejected_draft')
    assert 'monohybrid' not in answer['verification']['checks_applied']


def test_percentage_not_misread_as_a_bare_numeric_equality():
    assert not validate_math('The probability is 7/8 = 87.5%.')['incorrect']


def test_symbolic_derivative_does_not_require_a_spurious_numeric_substitution():
    client=Mock();client.generate.return_value=json.dumps(draft('$6*x^2$',steps=['Apply the power rule to the supplied polynomial.','The derivative simplifies to $6*x^2$.']))
    answer=generate_answer_result('Differentiate 2*x^3 with respect to x.','Mathematics',client=client)
    assert client.generate.call_count==1 and answer['status']=='ok'
    assert answer['math_validation']['task_check']['valid']
    assert not answer['presentation_validation']['issues']


def test_method_clause_is_not_a_requested_numeric_output():
    from question_tasks import requested_outputs
    q='Calculate the speed and kinetic energy at the bottom, using energy conservation.'
    tasks=requested_outputs(q)
    assert len(tasks)==2 and all('using' not in t['request'] for t in tasks)


def test_mechanics_checks_use_actual_physical_conditions_and_values():
    from physics_verification import physics_reference,check_physics_results
    q='A 4 kg block starts from rest on a frictionless slope of vertical height 20 m. Take g=9.8 m/s^2. Find speed and kinetic energy at the bottom.'
    reference=physics_reference(q)
    assert reference['outputs']['kinetic_energy']['value']==784
    good=draft('The speed is 19.79899 m/s and kinetic energy is 784 J.')
    bad=draft('The speed is 392 m/s and kinetic energy is 784 J.')
    assert check_physics_results(q,good)['valid'] and not check_physics_results(q,bad)['valid']
    collision='In one dimension a 3 kg cart at +5 m/s and a 2 kg cart at -1 m/s stick together. Neglect external impulse. Find final velocity and kinetic energy lost.'
    assert check_physics_results(collision,draft('Final velocity is 2.6 m/s; kinetic energy lost is 21.6 J.'))['valid']
    assert not check_physics_results(collision,draft('Final velocity is -2.6 m/s; kinetic energy lost is 21.6 J.'))['valid']


@pytest.mark.parametrize('q',[
    'A block rolls down a frictionless slope. Find its speed at the bottom.',
    'A block starts from rest on a frictionless slope of vertical height 20 m. Find speed at the bottom.',
    'Two carts collide elastically in one dimension. Find their velocities.',
    'In one dimension two carts stick together under an external impulse. Find their velocity.',
])
def test_mechanics_abstains_when_conditions_or_inputs_are_unsupported(q):
    from physics_verification import physics_reference
    assert physics_reference(q) is None


def draft(final,concept='Explain the requested educational concept.',steps=None):
    return dict(concept=concept,steps=steps or ['Use the stated definitions and distinguish the products.'],
                final_answer=final,uncertainty='',status='ok')


@pytest.mark.parametrize('text,incorrect',[
    ('The calculation is 18 / 6 = 4.',True),
    ('From the data, 12*4=49 gives the answer.',True),
    ('The calculation is 18 / 6 = 3.',False),
    ('Here 1.5+2.5=4.0 and 3/2=1.5.',False),
    ('The relation x^2+2=4 is to be solved.',False),
    ('The code literal `18/6=4` is not executed.',False),
    ('```python\n18/6=4\n```',False),
    ('Incorrect equality: 18/6=4',False),
    ('The equality 18/6=4 is wrong.',False),
    ('The arithmetic 2+2=4=5 is an unparsed chained claim.',False),
])
def test_explicit_inline_arithmetic(text,incorrect):
    assert validate_math(text)['incorrect'] is incorrect


@pytest.mark.parametrize('text,checked,valid',[
    ('3/8',True,True),('$3/8$',True,True),(r'\frac{3}{8}',True,True),
    ('3/7',True,False),('3/0',False,None),('3/8 or 1/2',False,None),('3:8',False,None),
])
def test_exact_fraction_is_one_scalar(text,checked,valid):
    check=check_scalar_final(dict(kind='arithmetic',expected=.375,unit=''),text)
    assert check['checked'] is checked
    if checked:assert check['valid'] is valid


@pytest.mark.parametrize('question,final,checked,valid',[
    ('What does transcription produce in a cell?','Transcription produces RNA.',True,True),
    ('What does transcription produce in a cell?','The product is RNA.',True,True),
    ('What does transcription produce in a cell?','Transcription produces protein.',True,False),
    ('What does DNA replication produce?','DNA replication produces RNA.',True,False),
    ('What does DNA replication produce?','DNA replication produces two DNA molecules.',True,True),
    ('What does transcription produce?','Transcription does not produce protein. The product is RNA.',True,True),
    ('What does transcription produce?','Transcription produces RNA. Translation produces protein.',True,True),
    ('Explain reverse transcription.','Reverse transcription produces DNA.',False,True),
    ('Explain RNA replication in an RNA virus.','RNA replication produces RNA.',False,True),
    ('Why does DNA replication require RNA primers?','Replication produces RNA primers transiently.',False,True),
    ('How does transcription initiate?','The promoter recruits RNA polymerase.',False,True),
])
def test_molecular_products_and_exceptions(question,final,checked,valid):
    check=check_concepts(question,draft(final))
    assert check['checked'] is checked
    assert check['valid'] is valid


@pytest.mark.parametrize('final,checked,valid',[
    ('2H2 + O2 -> 2H2O',True,True),
    ('H2 + O2 -> H2O',True,False),
    ('2H₂ + O₂ → 2H₂O',True,True),
    (r'$2H_{2} + O_{2} \rightarrow 2H_{2}O$',True,True),
    ('Xx2 + O2 -> Xx2O2',True,False),
    ('Ca(OH)2 + 2HCl -> CaCl2 + 2H2O',False,None),
    ('H+ + OH- -> H2O',False,None),
    ('Given unbalanced equation: H2 + O2 -> H2O',False,None),
    ('2H2 + O2 -> 2H2O; 2CO + O2 -> 2CO2',False,None),
    ('```python\nprint("H2 + O2 -> H2O")\n```',False,None),
])
def test_final_equation_atom_accounting(final,checked,valid):
    check=check_chemical_equation('Balance the chemical equation H2 + O2 -> H2O.',draft(final))
    assert check['checked'] is checked
    assert check['valid'] is valid


def test_no_chemical_verification_for_unrelated_arrow():
    assert not check_chemical_equation('Explain a flowchart.',draft('Input -> output.'))['checked']


@pytest.mark.parametrize('question,wrong,right',[
    ('What does transcription produce in an ordinary cell?','Transcription produces protein.','Transcription produces RNA.'),
    ('Balance the chemical equation H2 + O2 -> H2O.','H2 + O2 -> H2O','2H2 + O2 -> 2H2O'),
])
def test_one_bounded_correction_and_failed_draft_separation(question,wrong,right):
    client=Mock();client.generate.side_effect=[json.dumps(draft(wrong)),json.dumps(draft(right))]
    answer=generate_answer_result(question,client=client)
    assert client.generate.call_count==2 and answer['status']=='ok'
    assert answer['final_answer']==right and answer['verification']['status']=='passed_limited'
    client=Mock();client.generate.return_value=json.dumps(draft(wrong))
    answer=generate_answer_result(question,client=client)
    assert client.generate.call_count==2 and answer['status']=='uncertain'
    assert answer['verification']['status']=='failed'
    assert wrong in answer['rejected_draft']['final_answer']
    assert wrong not in answer['final_answer']


def test_inline_contradiction_is_repaired_without_changing_correct_final():
    good=draft(r'$3\,\mathrm{m/s^2}$',steps=[r'Formula: $a=F/m$.',r'Substitute: $a=18/6$.',r'Calculate: $18/6=3$.',r'Interpret: Acceleration is $3\,\mathrm{m/s^2}$.'])
    bad=dict(good,concept='The numerical division 18/6=4 gives acceleration.')
    client=Mock();client.generate.side_effect=[json.dumps(bad),json.dumps(good)]
    answer=generate_answer_result('A net force of 18 N acts on a 6 kg mass. Find the acceleration.','Physics',client=client)
    assert client.generate.call_count==2
    assert answer['final_answer']==good['final_answer']
    assert any(i['code']=='arithmetic' for i in answer['quality_repair']['initial_issues'])


def test_correct_fraction_answer_does_not_need_a_correction():
    a=draft('$3/8$',steps=[r'Formula: $r=a/b$.',r'Substitute: $r=3/8$.',r'Calculate: $3/8=0.375$.','Interpret: The fraction gives the exact quotient.'])
    client=Mock();client.generate.return_value=json.dumps(a)
    answer=generate_answer_result('Calculate 3 divided by 8.','Mathematics',client=client)
    assert client.generate.call_count==1
    assert answer['status']=='ok' and answer['final_answer']=='$3/8$'


def test_generated_links_are_disclosed_without_network_or_text_replacement():
    a=draft('See [a purported source](https://example.invalid/reference).')
    answer=parse_answer(json.dumps(a))
    assert answer['final_answer']==a['final_answer']
    assert answer['unverified_source_links']==['https://example.invalid/reference']
    code=parse_answer(json.dumps(draft('Use `https://example.invalid/api` as a code literal.')))
    assert not code['unverified_source_links']


def test_generated_link_disclosure_in_streamlit(tmp_path):
    from streamlit.testing.v1 import AppTest
    script=tmp_path/'link_test.py'
    script.write_text("import streamlit as st\nfrom ui_components import show_answer\n"+
        'show_answer('+repr(dict(draft('See [source](https://example.invalid/ref).'),
                                math_validation=dict(incorrect=False),unverified_source_links=['https://example.invalid/ref']))+')\n',encoding='utf-8')
    app=AppTest.from_file(str(script)).run(timeout=30)
    assert not app.exception
    assert any('not been independently verified' in c.value for c in app.caption)
@pytest.mark.parametrize('text,incorrect',[
    ('Current: 12/9=1.3333333 A.',False),
    ('Current: 12/9=1.3333334 A.',True),
    ('Current: 12/9=1.3333 A.',True),
    ('Current: 18/6=4 A.',True),
])
def test_inline_arithmetic_respects_tightly_bounded_display_rounding(text,incorrect):
    from math_support import validate_math
    assert validate_math(text)['incorrect'] is incorrect


def test_collision_speed_is_magnitude_and_initial_velocities_are_not_requested_results():
    from physics_verification import physics_reference,check_physics_results
    setup='In one dimension a 3 kg cart at -5 m/s and a 2 kg cart at +1 m/s stick together. Neglect external impulse. '
    q=setup+'Find final speed and kinetic energy lost.'
    assert physics_reference(q)['outputs']['final_speed']['value']==2.6
    assert check_physics_results(q,draft('Final speed is 2.6 m/s; kinetic energy lost is 21.6 J.'))['valid']
    assert not check_physics_results(q,draft('Final speed is -2.6 m/s; kinetic energy lost is 21.6 J.'))['valid']
    energy=setup+'Their initial velocities were stated above. Find kinetic energy lost.'
    assert set(physics_reference(energy)['outputs'])=={'kinetic_energy_lost'}


@pytest.mark.parametrize('equation',[
    r'14 N = 7 kg \times a',
    r'14 N = 7 kg \cdot a',
    '14 N = 7 kg a',
    r'Force: 14 N = 7 kg \times acceleration',
])
def test_symbolic_force_equation_is_not_a_literal_unit_conversion(equation):
    from answer_verification import check_quantity_equalities
    result=check_quantity_equalities(draft(equation))
    assert not result['checked'] and not result['issues']


@pytest.mark.parametrize('equation,valid',[
    ('1000 mA = 1 A',True),
    ('42 mA = 42 A',False),
    ('8 A = 8 V',False),
    ('Current: 1000 mA = 1 A.',True),
])
def test_literal_quantity_conversions_keep_value_and_dimension_checks(equation,valid):
    from answer_verification import check_quantity_equalities
    result=check_quantity_equalities(draft(equation))
    assert result['checked'] and result['valid'] is valid


def test_correct_symbolic_substitution_does_not_trigger_a_unit_correction():
    a=draft(r'The acceleration is $2\,\mathrm{m/s^2}$.',steps=[
        r'Formula: $F=ma$.',
        r'Substitute: $14\,N=7\,kg\times a$.',
        r'Calculate: $a=14/7=2\,\mathrm{m/s^2}$.',
        r'Interpret: The acceleration is $2\,\mathrm{m/s^2}$.'])
    client=Mock();client.generate.return_value=json.dumps(a)
    answer=generate_answer_result('A net force of 14 N acts on a 7 kg mass. Find the acceleration.','Physics',client=client)
    assert client.generate.call_count==1 and answer['status']=='ok'
    assert not answer['verification']['issues']

