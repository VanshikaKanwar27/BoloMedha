"""Record development-only deployment selection before any held-out inference."""
import argparse
import json
from datetime import datetime, timezone
from pathlib import Path

import pandas as pd

from evaluation_utils import fingerprint, metrics, save_json
from local_config import BASE, get_settings
from classification import introductory_difficulty

RESULTS = BASE / 'results/prototype_v2'
BASELINE = BASE / 'results/evaluation/educational_v1_20261020T151519930029Z'
SOURCES = ('classification.py', 'focused_review.py', 'inference_policy.py', 'rubric_classifier.py',
           'taxonomy_retrieval.py', 'chapter_taxonomy.py', 'chapter_descriptions.py', 'ollama_client.py', 'local_config.py', 'subject_review.py')


def runtime_snapshot():
    import requests
    settings = get_settings()
    with requests.Session() as session:
        session.trust_env = False
        response = session.get(settings.ollama_url + '/api/tags', timeout=5, allow_redirects=False)
        response.raise_for_status()
        installed = response.json()['models']
    model = next((item for item in installed if item['name'] == settings.ollama_model), None)
    if not model:
        raise ValueError('Selected Ollama model is not installed: ' + settings.ollama_model)
    return {'ollama_model': settings.ollama_model, 'ollama_digest': model['digest'],
            'ollama_url': settings.ollama_url, 'chapter_timeout': settings.chapter_timeout,
            'answer_timeout': settings.answer_timeout}


def ensure_test_unused():
    if any((RESULTS / 'evaluation').glob('heldout_*')):
        raise ValueError('The v2 held-out evaluation has already started. Do not reselect against this test; collect a new independent dataset version.')


def select(focused):
    ensure_test_unused()
    focused = focused.resolve()
    meta = json.loads((focused / 'metadata.json').read_text(encoding='utf-8'))
    if not meta['completed'] or meta['heldout_read'] or meta['code_sha256'] != fingerprint(BASE / 'src/focused_review.py'):
        raise ValueError('Focused development comparison is incomplete or has changed source.')
    rows = pd.read_csv(focused / 'predictions.csv').fillna('')
    old = pd.read_csv(BASELINE / 'predictions.csv').fillna('')
    baseline_meta = json.loads((BASELINE / 'metadata.json').read_text(encoding='utf-8'))
    if meta['dataset_sha256'] != baseline_meta['dataset_sha256'] or meta['dataset_sha256'] != fingerprint(BASE / 'data/evaluation/educational_v1.csv'):
        raise ValueError('Development dataset version differs from the baseline.')
    if set(rows.id) != set(old.id) or len(rows) != 60:
        raise ValueError('Selection requires the complete, matching development dataset.')
    standalone = metrics(rows.difficulty, rows.predicted_difficulty, ['Easy', 'Moderate', 'Tough'])
    rules = rows.question.map(introductory_difficulty)
    hybrid = [rule if isinstance(rule, str) else predicted for rule, predicted in zip(rules, rows.predicted_difficulty)]
    difficulty = metrics(rows.difficulty, hybrid, ['Easy', 'Moderate', 'Tough'])
    old_difficulty = metrics(old.difficulty, old.predicted_difficulty, ['Easy', 'Moderate', 'Tough'])
    use_difficulty = difficulty['accuracy'] > old_difficulty['accuracy'] and difficulty['macro_f1'] > old_difficulty['macro_f1']
    chapters, comparisons = [], {}
    for subject in ('Chemistry', 'Biology'):
        new_group, old_group = rows[rows.subject == subject], old[old.subject == subject]
        new_score = metrics(new_group.chapter, new_group.predicted_chapter)
        old_score = metrics(old_group.chapter, old_group.oracle_chapter)
        selected = new_score['accuracy'] > old_score['accuracy'] and new_score['macro_f1'] >= old_score['macro_f1']
        comparisons[subject] = {'candidate': new_score, 'incumbent': old_score, 'selected': selected}
        if selected:
            chapters.append(subject)
    policy = BASE / 'src/inference_policy.py'
    policy.write_text('"""Development-selected local inference policy; original artifacts remain unchanged."""\n\n'
                      f'DIFFICULTY_REVIEW = {use_difficulty!r}\nSHORTLIST_SUBJECTS = {tuple(chapters)!r}\n'
                      f'SELECTION_ID = {focused.name!r}\n', encoding='utf-8')
    frozen = json.loads((BASE / 'data/evaluation/prototype_v2/freeze.json').read_text(encoding='utf-8'))
    selection = {'stage': 'candidate-awaiting-full-development-verification', 'created_utc': datetime.now(timezone.utc).isoformat(),
                 'development_run': focused.relative_to(BASE).as_posix(), 'baseline_run': BASELINE.relative_to(BASE).as_posix(),
                 'dataset_sha256': meta['dataset_sha256'], 'heldout_sha256': frozen['sha256'],
                 'heldout_predictions_read': False, 'difficulty_review': use_difficulty, 'shortlist_subjects': chapters,
                 'difficulty_comparison': {'candidate': difficulty, 'standalone_reviewer': standalone, 'incumbent': old_difficulty,
                                          'existing_rules_changed': False, 'rule_hits': rows[rules.notna()].id.tolist()},
                 'chapter_comparisons_gold_subject': comparisons,
                 'selection_rule': 'Strict development accuracy gain and no macro-F1 decrease; preserve other subject routes.',
                 'fallback_note': 'Shortlist abstention retries the original full taxonomy; transport failure does not repeat a request. Full development pipeline must be verified before held-out inference.',
                 'subject_review_note': 'Qwen reviews only DistilBERT confidence below the pre-existing 0.6 warning threshold. Added after an observed live UI routing failure; no held-out predictions used.',
                 'source_sha256': {name: fingerprint(BASE / 'src' / name) for name in SOURCES}}
    selection['selector_sha256'] = fingerprint(Path(__file__))
    save_json(RESULTS / 'selection.json', selection)
    print({'difficulty_review': use_difficulty, 'shortlist_subjects': chapters,
           'focused_difficulty': (difficulty['accuracy'], difficulty['macro_f1'])})


def finalize():
    ensure_test_unused()
    path = RESULTS / 'selection.json'
    selected = json.loads(path.read_text(encoding='utf-8'))
    for name, digest in selected['source_sha256'].items():
        if fingerprint(BASE / 'src' / name) != digest:
            raise ValueError('Inference sources changed after selection: ' + name)
    latest = json.loads((RESULTS / 'development_latest.json').read_text(encoding='utf-8'))
    run = BASE / latest['run']
    meta = json.loads((run / 'metadata.json').read_text(encoding='utf-8'))
    if not meta['completed'] or meta['selected_source_sha256'] != selected['source_sha256']:
        raise ValueError('No complete development run with the selected sources.')
    scores = json.loads((run / 'summary.json').read_text(encoding='utf-8'))['metrics']
    baseline = json.loads((BASELINE / 'qualified_metrics/summary.json').read_text(encoding='utf-8'))['metrics']
    for task in ('chapter_end_to_end', 'difficulty'):
        if scores[task]['accuracy'] < baseline[task]['accuracy'] or scores[task]['macro_f1'] < baseline[task]['macro_f1']:
            raise ValueError('Selected pipeline regressed on development ' + task + '; review before held-out evaluation.')
    runtime = runtime_snapshot()
    if runtime['ollama_model'] != meta['ollama_model']:
        raise ValueError('Ollama model changed since development evaluation.')
    settings = get_settings()
    for name, digest in meta['model_sha256'].items():
        if fingerprint(settings.models / name) != digest:
            raise ValueError('Local artifact changed since development evaluation: ' + name)
    selected.update(stage='final-before-heldout', finalized_utc=datetime.now(timezone.utc).isoformat(),
                    full_development_run=latest['run'], full_development_metrics=scores,
                    runtime=runtime, model_sha256=meta['model_sha256'], finalizer_sha256=fingerprint(Path(__file__)))
    save_json(path, selected)
    print('Configuration finalized before held-out inference.')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--focused', type=Path)
    parser.add_argument('--finalize', action='store_true')
    args = parser.parse_args()
    if args.finalize:
        finalize()
    elif args.focused:
        select(args.focused)
    else:
        parser.error('--focused or --finalize is required')
