"""Offline Phase 3A data contracts; no classifier or Ollama inference."""
import csv
import json
import sys
from collections import Counter, defaultdict
from pathlib import Path

import pytest

AUDIT = Path(__file__).resolve().parents[1] / 'reports/phase3_dataset'
sys.path.insert(0, str(AUDIT))
from data_core import (context_flags, gold_eligible, group_records, item_id,
                       near_pairs, normalize_question, notation_key, parse_choices,
                       resolve_values, difficulty_value, lossy_identity)
from prepare import CONFLICT_FLAGS, DEST, FIELDS, align_records, chapter_claims
from preservation import sha256
from taxonomy import chapters, lookup, alias_key


@pytest.mark.parametrize('text', [
    r'Find \(\dfrac{6}{3}−1\).', 'CO and Co are different; x² + x₂ = 12.',
    'def f():\r\n    return "A  B"  \r\n',
    'SELECT department, AVG(salary) FROM employees GROUP BY department;',
    'A &lt; B &amp; C', r'Compute \[\displaystyle\tfrac{2}{3}\] now.',
])
def test_normalization_idempotent(text):
    clean = normalize_question(text)
    assert normalize_question(clean) == clean


def test_normalization_preserves_scientific_and_code_meaning():
    assert normalize_question('CO Co co x² x₂ 6 Ω 3 Ω') == 'CO Co co x² x₂ 6 Ω 3 Ω'
    assert normalize_question('def f():\r\n    return "A  B"  ') == 'def f():\n    return "A  B"'
    assert normalize_question(r'Find \(\dfrac{6}{3}−1\).') == r'Find $\frac{6}{3}-1$.'
    assert notation_key(r'a \times b') != notation_key(r'a \cdot b')
    assert item_id('CO', []) != item_id('Co', [])
    assert item_id('a + b', []) != item_id('a - b', [])


def test_choices_order_is_part_of_item_identity():
    a = parse_choices('["A | B", "C"]')
    assert a == ['A | B', 'C']
    assert parse_choices('Tall | Short') == ['Tall', 'Short']
    assert parse_choices("['Tall', 'Short']") == ['Tall', 'Short']
    assert item_id('Which phenotype?', a) != item_id('Which phenotype?', a[::-1])
    assert parse_choices('not a choices list') == ['not a choices list']


def test_lossy_stems_preserve_distinct_source_item_identity():
    assert lossy_identity('[IMAGE]') and lossy_identity('has four choices')
    assert not lossy_identity('Calculate the current in a resistor of 6 ohms across a 12 V battery.')
    assert item_id('[IMAGE]', [], 'source|Q1') != item_id('[IMAGE]', [], 'source|Q2')


def test_conflicting_difficulty_is_not_resolved_by_majority():
    value, values = resolve_values(['Easy', 'Easy', 'hard'], difficulty_value)
    assert value == '' and values == ['Easy', 'Tough']
    assert resolve_values(['Medium', 'Moderate'], difficulty_value)[0] == 'Moderate'
    assert 'missing_or_conflicted_difficulty' not in CONFLICT_FLAGS


def record(question, **kwargs):
    return dict(question=question, source_papers=set(), stable_source_ids=set(),
                protected_reasons=set(), training_exposure=False, quality_flags=set(), **kwargs)


def test_family_and_paper_transitivity_protects_all_related_items():
    rows = {'a':record('Same stem'), 'b':record('Same stem'), 'c':record('Different item')}
    rows['a']['protected_reasons'].add('old_test')
    rows['b']['source_papers'].add('paper1')
    rows['c']['source_papers'].add('paper1')
    assignments, edges = group_records(rows)
    assert {v['proposed_role'] for v in assignments.values()} == {'protected_legacy_evaluation'}
    assert len({v['leakage_group_id'] for v in assignments.values()}) == 1
    assert assignments['a']['family_group_id'] != assignments['c']['family_group_id']
    assert any(e['method'] == 'same_source_paper' for e in edges)


def test_prior_training_group_cannot_be_new_evaluation():
    rows = {'a':record('One'), 'b':record('Another')}
    rows['a']['training_exposure'] = True
    rows['a']['source_papers'].add('paper1')
    rows['b']['source_papers'].add('paper1')
    assignments, _ = group_records(rows)
    assert all(v['proposed_role'] == 'train_pending_review' for v in assignments.values())


def test_stable_source_id_collision_is_flagged_and_contained():
    rows = {'a':record('One'), 'b':record('Another')}
    for row in rows.values(): row['stable_source_ids'].add('source|Q1')
    assignments, _ = group_records(rows)
    assert len({v['family_group_id'] for v in assignments.values()}) == 1
    assert all('source_id_text_or_choice_collision' in r['quality_flags'] for r in rows.values())


def test_numeric_variants_group_without_rewriting_text():
    a = 'Two resistors of 6 and 3 ohms are connected across a 12 volt supply. Find the current.'
    b = 'Two resistors of 8 and 4 ohms are connected across a 24 volt supply. Find the current.'
    rows = {'a':record(a), 'b':record(b)}
    assignments, _ = group_records(rows)
    assert assignments['a']['family_group_id'] == assignments['b']['family_group_id']
    assert rows['a']['question'] == a and rows['b']['question'] == b


def test_near_duplicate_discovery_does_not_claim_verification():
    a = 'Calculate the equivalent resistance of two parallel resistors connected to a battery.'
    b = 'Calculate the equivalent resistance of two parallel resistors connected to the battery.'
    pairs = near_pairs({'a':record(a), 'b':record(b)}, block_size=1)
    assert len(pairs) == 1
    assert pairs[0]['verified_semantic_duplicate'] is False


def test_context_loss_is_flagged_without_inventing_options():
    flags = context_flags('In the figure shown below, which option is correct? [IMAGE]', [], ['hf:cais/mmlu'])
    assert {'unresolved_image_placeholder','source_options_not_preserved'} <= flags


def test_gold_gate_requires_complete_independent_adjudication():
    row = dict(subject='Biology', **{'class':'12'}, unit='Genetics', chapter='Inheritance',
               difficulty='Easy', source=['source'], quality_flags=[], exam_type='')
    assert not gold_eligible(row, {'decision':'educator_verified'})
    decision = dict(reviewer_1_id='educator1',reviewer_2_id='educator2',reviewed_at='2026-10-22',
        reference='official reference',adjudicator_id='educator3',decision='educator_verified',
        verified_fields=['subject','class','unit','chapter','difficulty','completeness'])
    assert gold_eligible(row, decision)
    assert not gold_eligible(row, dict(decision, reviewer_2_id='educator1'))
    assert not gold_eligible(dict(row, quality_flags=['missing_context']), decision)
    assert not gold_eligible(dict(row, exam_type='NEET'), decision)
    assert not gold_eligible(dict(row, difficulty=''), decision)


def test_taxonomy_scope_ids_and_ambiguous_labels():
    catalog = chapters()
    assert len(catalog) == 130
    assert len({r['chapter_id'] for r in catalog}) == 130
    assert Counter(r['subject'] for r in catalog) == {
        'Mathematics':27,'Physics':28,'Chemistry':19,'Biology':32,'Computer Science':24}
    aliases = lookup(catalog)
    assert len(aliases[('Biology',alias_key('Genetics and Evolution'))]) == 3
    assert len(aliases[('Mathematics',alias_key('Probability'))]) == 2
    assert len(aliases[('Computer Science',alias_key('Algorithms'))]) == 3
    assert ('Computer Science',alias_key('Boolean Logic')) not in aliases
    assert all(r['exam_categories'] == [] for r in catalog)
    assert all(r['reference_url'].startswith('https://ncert.nic.in/') for r in catalog)


def test_predictions_and_subtopics_are_not_chapter_targets():
    assert chapter_claims(Path('data/biology_pilot.csv'), {'predicted_chapter':'Evolution'}) == []
    assert chapter_claims(Path('data/expanded/master.csv'), {'chapter':'Equilibrium','topic':'Pressure'}) == [('chapter','Equilibrium')]


def test_alignment_does_not_infer_exam_from_biology_collection():
    from collections import defaultdict
    r = record('A complete question stem')
    r.update(claims=defaultdict(list), choices=[],source_ids={'hf:sweatSmile/neet-biology-qa'},
             question_types=set(), answers=set())
    r['claims']['subject'].append(dict(value='Biology',origin='source_metadata_unverified',occurrence_id='x'))
    align_records({'x':r}, chapters())
    assert r['exam_type'] == ''
    assert r['chapter'] == ''
    assert r['difficulty'] == ''


@pytest.fixture(scope='module')
def prepared():
    assert (DEST/'manifest.json').is_file(), 'Run reports/phase3_dataset/prepare.py first.'
    with (DEST/'all_review_candidates.csv').open(encoding='utf-8-sig',newline='') as handle:
        return list(csv.DictReader(handle))


def test_release_contract_and_no_automatic_gold(prepared):
    assert len({r['question_id'] for r in prepared}) == len(prepared)
    assert all(set(FIELDS) <= set(r) for r in prepared)
    assert all(r['verification_status'] == 'pending_educator_review' for r in prepared)
    assert all(r['gold'] == r['training_ready'] == 'False' for r in prepared)
    assert all(normalize_question(r['question']) == r['question'] for r in prepared)
    for split in ('train','validation','test'):
        with (DEST/'gold'/f'{split}.csv').open(encoding='utf-8-sig',newline='') as handle:
            assert list(csv.DictReader(handle)) == []


def test_release_groups_and_known_papers_do_not_cross_roles(prepared):
    for field in ('family_group_id','leakage_group_id','source_papers'):
        roles = defaultdict(set)
        for r in prepared:
            keys = json.loads(r[field]) if field == 'source_papers' else [r[field]]
            for key in keys: roles[key].add(r['proposed_role'])
        assert all(len(values) == 1 for values in roles.values())
    assert all(r['prior_training_exposure'] == 'False' for r in prepared if r['proposed_role'] in ('validation_pending_review','test_pending_review'))


def test_release_manifest_matches_files():
    manifest = json.loads((DEST/'manifest.json').read_text(encoding='utf-8'))
    for name, expected in manifest['output_sha256'].items():
        assert sha256(DEST/name) == expected, name
    assert manifest['no_model_calls'] and manifest['no_retraining']


def test_every_input_question_occurrence_has_a_preserved_raw_record(prepared):
    raw = [json.loads(line) for line in (DEST/'raw_occurrences.jsonl').read_text(encoding='utf-8').splitlines()]
    ids = {r['occurrence_id'] for r in raw}
    assert len(ids) == len(raw)
    for r in prepared:
        assert set(json.loads(r['raw_occurrence_ids'])) <= ids
        assert int(r['occurrence_count']) == len(json.loads(r['raw_occurrence_ids']))
