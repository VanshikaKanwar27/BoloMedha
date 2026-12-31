"""Final engineering regressions: synthetic records only, no real approvals."""
import pytest

from test_annotation_phase3b import real_data, data, store, vote, submit_pair, approval
from annotation_store import ReviewError
from question_tasks import requested_outputs
from answer_verification import deterministic_repair, task_references
from sql_verification import check_sql
from answer_verification import check_units, quantities
from answer_verification import check_concepts
from numerical_verification import reference_calculation, check_scalar_final
from gas_equilibrium import pressure_reference, direction_issues
from answer_generator import generate_answer_result
from unittest.mock import Mock
import json
from pathlib import Path


def test_authenticated_paper_remains_reserved_after_reopen(store, vote):
    ids = submit_pair(store, vote, 'synthetic_1')
    store.act('synthetic_1', 'judge', 'approve', approval(vote, ids), 2)
    store.act('synthetic_1', 'judge', 'reopen', {'reason': 'Synthetic correction'}, 3)
    ids = submit_pair(store, vote)
    with pytest.raises(ReviewError, match='cross split'):
        store.act('synthetic_0', 'judge', 'approve', approval(vote, ids), 2)
    assert store.approved_records() == []


def test_peer_draft_does_not_hide_existing_review_disagreement(store, vote):
    store.act('synthetic_0', 'r1', 'submit', vote, 0)
    store.act('synthetic_0', 'r2', 'submit', dict(vote, difficulty='Tough'), 1)
    assert store.act('synthetic_0', 'judge', 'draft', {}, 2)['state'] == 'needs-adjudication'


@pytest.mark.parametrize('target', ['tall offspring', 'a heterozygous offspring', 'TT offspring'])
def test_unrecognized_probability_target_is_not_replaced_by_recessive_result(target):
    question = f'For Tt × Tt, what is the probability of {target}?'
    tasks = requested_outputs(question)
    assert 'recessive_probability' not in {t['id'] for t in tasks}
    assert deterministic_repair(tasks, task_references(question, tasks)) is None


def test_sql_descending_aggregate_has_correct_reference_order():
    question = 'Write SQL for Employees(department, salary) returning each department and its average salary ordered by average salary descending.'
    good = 'SELECT department, AVG(salary) AS a FROM Employees GROUP BY department ORDER BY a DESC;'
    wrong = good.replace('DESC', 'ASC')
    assert check_sql(question, good)['valid']
    assert not check_sql(question, wrong)['valid']


def test_unsupported_sql_ordering_is_not_reported_semantically_verified():
    question = 'Write SQL for Employees(department, salary) returning each department and its average salary ordered by length of department name.'
    sql = 'SELECT department, AVG(salary) FROM Employees GROUP BY department ORDER BY length(department);'
    result = check_sql(question, sql)
    assert result['valid'] and not result['semantics_checked']


def test_sql_additional_row_filter_is_not_silently_ignored():
    question = 'Write SQL returning department and average salary from Employees(department, salary), excluding employees with salary below 50000.'
    sql = 'SELECT department, AVG(salary) FROM Employees GROUP BY department;'
    assert not check_sql(question, sql)['semantics_checked']


def test_metres_are_not_accepted_as_molar_concentration():
    reference = {'unit': 'mol/L', 'expected': .2}
    assert not check_units(reference, '0.2 m')['valid']
    assert check_units(reference, '0.2 M')['valid']


def test_megaohms_and_milliohms_have_distinct_scales():
    assert quantities('2 Mohm')[0]['value'] == 2_000_000
    assert quantities('2 mohm')[0]['value'] == .002


def test_indeterminate_symbolic_equation_does_not_claim_passed_verification():
    client = Mock()
    client.generate.return_value = json.dumps(dict(concept='An equation', steps=['Consider $x^2=4$.'],
        final_answer='The equation is $x^2=4$.', uncertainty='', status='ok'))
    result = generate_answer_result('State an example of a quadratic equation.', client=client)
    assert result['verification']['status'] == 'not_checked'
    assert 'explicit equations' not in result['verification']['checks_applied']


def test_educator_ui_full_synthetic_approval_and_isolated_export(tmp_path, monkeypatch, data, vote):
    """Exercise real widgets/persistence without creating any real educator gold."""
    import annotation_data
    from annotation_store import ReviewStore
    from streamlit.testing.v1 import AppTest
    monkeypatch.setattr(annotation_data, 'load_release', lambda: data)
    # Keep even a failing legacy export within the disposable test directory.
    monkeypatch.setattr(annotation_data, 'REPORT', tmp_path / 'legacy_report')
    path = tmp_path / 'review.sqlite3'
    monkeypatch.setenv('ROBOVAANI_ANNOTATION_DB', str(path))
    source = Path(__file__).resolve().parents[1] / '01_educational_models/src/annotation_dashboard.py'
    app = AppTest.from_file(str(source)).run(timeout=60)
    assert not app.exception
    key = 'synthetic_0'
    for actor in ('reviewer_a', 'reviewer_b', 'adjudicator'):
        app.text_input(key='reviewer_id').input(actor)
        app.text_input(key='reviewer_name').input('Synthetic ' + actor)
        app.text_input(key='qualifications').input('Test fixture; not an educator approval')
        app.multiselect(key='expertise').set_value(['Biology'])
        app.checkbox(key='educator').check()
        app.button(key='register_reviewer').click().run(timeout=60)
        prefix = key + '|' + actor + '|'
        app.selectbox(key=prefix+'subject').select('Biology').run(timeout=60)
        app.selectbox(key=prefix+'class').select('12').run(timeout=60)
        app.selectbox(key=prefix+'chapter_id').select(vote['chapter_id'])
        app.selectbox(key=prefix+'difficulty').select('Easy')
        next(w for w in app.checkbox if w.label.startswith('I checked')).check()
        for label, field in [('Label rationale and learner prerequisites', 'rationale'),
                             ('Completeness checks / unresolved issues', 'completeness_notes'),
                             ('Reference solution / curriculum evidence', 'reference'),
                             ('Source rights / attribution evidence', 'rights_evidence'),
                             ('Paper/group authentication evidence', 'paper_evidence')]:
            next(w for w in app.text_area if w.label == label).input(vote[field])
        next(w for w in app.text_input if w.label.startswith('Authenticated source paper')).input(vote['paper_id'])
        next(w for w in app.checkbox if w.label.startswith('I authenticated')).check()
        if actor == 'adjudicator':
            history = ReviewStore(path, data).snapshot(key)['history']
            ids = [e['seq'] for e in history if e['action'] == 'submit']
            next(w for w in app.multiselect if w.label.startswith('Submitted reviews')).set_value(ids)
            next(w for w in app.text_area if w.label.startswith('Adjudication rationale')).input('Synthetic adjudication')
            next(b for b in app.button if b.label == 'Approve after adjudication').click().run(timeout=60)
        else:
            next(b for b in app.button if b.label == 'Submit review').click().run(timeout=60)
        assert not app.exception and not app.error
    store = ReviewStore(path, data)
    assert store.snapshot(key)['state'] == 'approved'
    assert len(store.approved_records()) == 1
    next(b for b in app.button if b.label == 'Export explicitly approved gold snapshots').click().run(timeout=60)
    assert not app.exception and not app.error
    exports = list((tmp_path / 'exports').glob('*/train.jsonl'))
    assert len(exports) == 1
    assert len(exports[0].read_text().splitlines()) == 1
    assert json.loads(exports[0].read_text())['question_id'] == key


def test_balanced_gas_equilibrium_rejects_wrong_named_side():
    question = 'For N2(g) + 3H2(g) ⇌ 2NH3(g), explain how increasing pressure affects equilibrium position and K at constant temperature.'
    bad = dict(concept='Pressure response', steps=[], final_answer='K remains unchanged. Increasing pressure shifts toward the side with fewer gas molecules, which is the reactants side.')
    assert not check_concepts(question, bad)['valid']
    good = dict(bad, final_answer='K remains unchanged. Compression shifts towards the products side.')
    assert check_concepts(question, good)['valid']


def test_frictionless_rest_energy_speed_is_checked():
    question = 'A block starts from rest and slides down a frictionless slope from a vertical height of 5 m. Find its speed at the bottom using conservation of energy. Take g = 9.8 m/s^2.'
    reference = reference_calculation(question)
    assert reference is not None
    assert reference['expected'] == pytest.approx(98 ** .5)
    assert not check_scalar_final(reference, '7 m/s')['valid']
    assert check_scalar_final(reference, '9.9 m/s')['valid']


@pytest.mark.parametrize('reaction,change,expected', [
    ('N2O4(g) ⇌ 2NO2(g)', 'increasing pressure by compression', 'reactants'),
    ('N2O4(g) ⇌ 2NO2(g)', 'decreasing pressure by expansion', 'products'),
    ('H2(g) + I2(g) ⇌ 2HI(g)', 'compression', 'unchanged'),
    ('CaCO3(s) ⇌ CaO(s) + CO2(g)', 'compression', 'reactants'),
])
def test_gas_pressure_reference_general_stoichiometry(reaction, change, expected):
    question = f'For {reaction}, explain equilibrium under {change} at constant temperature.'
    assert pressure_reference(question)['expected_shift'] == expected


@pytest.mark.parametrize('question', [
    'For N2(g) + H2(g) ⇌ NH3(g), explain increasing pressure at constant temperature.',
    'For N2 + 3H2 ⇌ 2NH3, explain increasing pressure at constant temperature.',
    'For N2(g) + 3H2(g) ⇌ 2NH3(g), explain adding inert gas at constant temperature.',
    'For N2(g) + 3H2(g) ⇌ 2NH3(g), explain increasing pressure and decreasing pressure at constant temperature.',
])
def test_ambiguous_or_unbalanced_pressure_reference_abstains(question):
    assert pressure_reference(question) is None


def test_energy_reference_variants_and_abstention():
    base = 'A block starts from rest and slides down a frictionless slope from a vertical height of 20 m. Find its speed at the bottom. Take g = 10 m/s^2.'
    assert reference_calculation(base)['expected'] == 20
    assert reference_calculation(base.replace('slides', 'rolls')) is None
    assert reference_calculation(base.replace('g = 10 m/s^2', 'Earth gravity')) is None
    assert not check_units({'unit':'m/s'}, '20 m/s^2')['valid']
