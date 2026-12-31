"""Five-subject diagnostic evaluation using the same inference path as the app."""
import argparse
import json
import platform
import time
from pathlib import Path

import pandas as pd
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity

from classification import Classifier, SUBJECTS, load_models
from evaluation_utils import export_metrics, fingerprint, latency, new_run, normalize, save_csv, save_json
from local_config import BASE, get_settings
from ollama_client import OllamaError
from performance import MemoryMonitor


class UnavailableClient:
    def chapter(self, *_):
        raise OllamaError('Ollama disabled for this evaluation run.')

    def generate(self, *_, **__):
        raise OllamaError('Ollama disabled for this evaluation run.')


def validate_dataset(frame, classifier):
    required = {'id', 'question', 'subject', 'chapter', 'difficulty', 'review_status'}
    if not required.issubset(frame.columns) or frame.empty:
        raise ValueError('Evaluation CSV is empty or lacks required columns.')
    if frame.id.duplicated().any() or frame.question.map(normalize).duplicated().any():
        raise ValueError('Duplicate evaluation IDs or questions.')
    for row in frame.itertuples():
        if row.subject not in SUBJECTS or row.chapter not in classifier.chapters(row.subject):
            raise ValueError(f'Invalid subject/chapter label for {row.id}.')
        if row.difficulty not in ('Easy', 'Moderate', 'Tough') or not row.question.strip():
            raise ValueError(f'Invalid difficulty/question for {row.id}.')


def training_overlap(frame, output):
    paths = [BASE / 'data/mmlu/classifier_splits/train.csv', BASE / 'data/jee/difficulty_splits/train_final.csv',
             BASE / 'data/jee/topic/clean/splits/mathematics/train.csv',
             BASE / 'data/jee/topic/clean/splits/physics/train.csv',
             BASE / 'data/expanded/robovaani_training_candidates.csv']
    train = pd.concat([pd.read_csv(p, usecols=['question']).assign(source=p.relative_to(BASE).as_posix()) for p in paths]).fillna('')
    train = train.drop_duplicates('question').reset_index(drop=True)
    exact = set(frame.question.map(normalize)) & set(train.question.map(normalize))
    features = TfidfVectorizer(analyzer='char_wb', ngram_range=(3, 5), max_features=40000).fit_transform(
        pd.concat([train.question, frame.question]))
    scores = cosine_similarity(features[len(train):], features[:len(train)])
    candidates = []
    for i, values in enumerate(scores):
        j = int(values.argmax())
        if values[j] >= .85:
            candidates.append({'id': frame.iloc[i].id, 'question': frame.iloc[i].question,
                               'train_question': train.iloc[j].question, 'source': train.iloc[j].source,
                               'similarity': float(values[j])})
    save_csv(output / 'overlap_candidates.csv', candidates)
    result = {'normalized_exact_overlap': len(exact), 'near_duplicate_candidates': len(candidates),
              'similarity_threshold': .85, 'training_sha256': {p.relative_to(BASE).as_posix(): fingerprint(p) for p in paths},
              'caveat': 'Checks available local training/candidate files only; semantic paraphrases and foundation pretraining are not excluded.'}
    save_json(output / 'overlap_audit.json', result)
    if exact:
        raise ValueError('Evaluation data overlaps training data. Review overlap_audit.json.')


def metric_targets(task, rows, actual, predicted):
    if task in ('chapter_end_to_end', 'chapter_gold_subject'):
        # Names such as Thermodynamics and Biomolecules occur in multiple
        # subjects. Do not credit a chapter selected under the wrong subject.
        pred_subject = 'subject' if task == 'chapter_gold_subject' else 'predicted_subject'
        return ([r['subject'] + ' :: ' + r[actual] for r in rows],
                [r[pred_subject] + ' :: ' + r[predicted] for r in rows])
    return [r[actual] for r in rows], [r[predicted] for r in rows]


def summarize_results(output, results, summary):
    for task, actual, predicted in [('subject', 'subject', 'predicted_subject'), ('chapter_end_to_end', 'chapter', 'predicted_chapter'),
                                    ('chapter_gold_subject', 'chapter', 'oracle_chapter'), ('difficulty', 'difficulty', 'predicted_difficulty'),
                                    ('difficulty_raw_model', 'difficulty', 'raw_difficulty')]:
        labels = list(SUBJECTS) if actual == 'subject' else ['Easy', 'Moderate', 'Tough'] if actual == 'difficulty' else None
        score = export_metrics(output, task, *metric_targets(task, results, actual, predicted), labels)
        summary['metrics'][task] = {k: score[k] for k in ('n', 'accuracy', 'precision_macro', 'recall_macro', 'macro_f1')}
        for subject in SUBJECTS:
            group = [r for r in results if r['subject'] == subject]
            per_labels = None if task == 'subject' else labels
            per = export_metrics(output, task + '_' + subject.replace(' ', '_'), *metric_targets(task, group, actual, predicted), per_labels)
            summary['per_subject'].setdefault(subject, {})[task] = {k: per[k] for k in ('n', 'accuracy', 'macro_f1')}
    for subject in ('Mathematics', 'Physics'):
        group = [r for r in results if r['subject'] == subject]
        score = export_metrics(output, 'chapter_raw_ml_' + subject, [r['chapter'] for r in group], [r.get('raw_ml_chapter') or 'ERROR' for r in group])
        summary['per_subject'][subject]['chapter_raw_ml'] = {k: score[k] for k in ('n', 'accuracy', 'macro_f1')}
    for key in ('subject_ms', 'chapter_ms', 'difficulty_ms', 'total_ms_including_oracle'):
        summary['latency'][key] = latency(float(r[key]) for r in results if r.get(key) != '' and key in r)
    errors = [r for r in results if r['subject'] != r['predicted_subject'] or r['chapter'] != r['predicted_chapter'] or r['difficulty'] != r['predicted_difficulty'] or r['error']]
    save_csv(output / 'errors.csv', errors)
    for subject in SUBJECTS:
        save_csv(output / ('errors_' + subject.replace(' ', '_') + '.csv'), [r for r in errors if r['subject'] == subject])
    save_csv(output / 'summary.csv', [dict(task=task, **scores) for task, scores in summary['metrics'].items()])
    save_json(output / 'summary.json', summary)
    return summary


def summarize_saved_run(run_path):
    run_path = Path(run_path)
    output = run_path / 'qualified_metrics'
    output.mkdir(exist_ok=False)
    rows = pd.read_csv(run_path / 'predictions.csv').fillna('').to_dict('records')
    summary = json.loads((run_path / 'summary.json').read_text(encoding='utf-8'))
    summary.update(metrics={}, per_subject={}, latency={})
    summarize_results(output, rows, summary)
    save_json(output / 'metadata.json', {'source_predictions_sha256': fingerprint(run_path / 'predictions.csv'),
              'summarizer_sha256': fingerprint(Path(__file__)), 'inference_rerun': False,
              'definition': 'Global chapter targets qualified by subject; raw inference predictions and original exports preserved.'})
    print(output)
    return output


def run(dataset, without_ollama=False, limit=None, output_parent=None, run_name='educational_v1', provenance=None, enhanced=True):
    settings = get_settings()
    output = new_run(output_parent or BASE / 'results/evaluation', run_name)
    frame = pd.read_csv(dataset).fillna('')
    if limit:
        # Explicit smoke subsets are recorded, never silently represented as a full run.
        frame = frame.head(limit)
    metadata = {'dataset': Path(dataset).resolve().relative_to(BASE).as_posix() if Path(dataset).resolve().is_relative_to(BASE) else str(dataset),
                'dataset_sha256': fingerprint(dataset), 'n': len(frame), 'python': platform.python_version(),
                'ollama_model': settings.ollama_model, 'without_ollama': without_ollama, 'limit': limit, 'enhanced_policy': enhanced,
                'label_review_status': frame.review_status.value_counts().to_dict(), 'completed': False,
                'caveat': 'Provisional AI-authored labels; diagnostic development evaluation, not expert-validated blind testing.'}
    metadata['code_sha256'] = {name: fingerprint(BASE / 'src' / name) for name in
                               ('classification.py', 'chapter_taxonomy.py', 'chapter_descriptions.py', 'ollama_client.py', 'evaluate_local.py')}
    metadata['platform'] = platform.platform()
    if provenance:
        metadata.update(provenance)
    metadata['ollama_options'] = {'temperature': 0, 'seed': 42, 'num_ctx': 4096, 'chapter_num_predict': 120}
    save_json(output / 'metadata.json', metadata)
    with MemoryMonitor() as memory:
        start = time.perf_counter()
        models = load_models(settings)
        total_load = time.perf_counter() - start
        classifier = Classifier(models, client=UnavailableClient() if without_ollama else None, enhanced=enhanced)
        validate_dataset(frame, classifier)
        training_overlap(frame, output)
        results = []
        for index, source in enumerate(frame.to_dict('records'), 1):
            row = dict(source)
            start = time.perf_counter()
            try:
                info = classifier.classify(row['question'])
                row.update(predicted_subject=info['subject'], predicted_chapter=info['chapter'],
                           raw_subject=info.get('raw_subject'), subject_method=info.get('subject_method'),
                           predicted_difficulty=info['difficulty'], raw_difficulty=info['raw_difficulty'],
                           confidence=info['confidence'], chapter_method=info['chapter_method'],
                           warnings='; '.join(info['warnings']), **info['timings'])
                if info['subject'] == row['subject']:
                    row['oracle_chapter'] = info['chapter']
                else:
                    row['oracle_chapter'] = classifier.predict_chapter(row['question'], row['subject'])[0]
                if row['subject'] in ('Mathematics', 'Physics'):
                    row['raw_ml_chapter'] = str(getattr(models, row['subject'].lower()).predict([row['question']])[0])
                else:
                    row['raw_ml_chapter'] = ''
                row['error'] = ''
            except Exception as exc:
                row.update(predicted_subject='ERROR', predicted_chapter='ERROR', oracle_chapter='ERROR',
                           predicted_difficulty='ERROR', raw_difficulty='ERROR', error=str(exc))
            row['total_ms_including_oracle'] = (time.perf_counter() - start) * 1000
            results.append(row)
            save_csv(output / 'predictions.csv', results)
            print(f"{index}/{len(frame)} {row['id']} | {row['predicted_subject']} | {row['predicted_chapter']}", flush=True)
    summary = {'load_models_total_seconds_including_imports': total_load, 'load_artifacts_seconds': models.load_seconds,
               'memory': memory.result(), 'metrics': {}, 'per_subject': {}, 'latency': {}}
    summarize_results(output, results, summary)
    metadata['completed'] = True
    metadata['model_sha256'] = {p.relative_to(settings.models).as_posix(): fingerprint(p) for p in settings.models.rglob('*')
                                if p.is_file() and (p.suffix == '.joblib' or p.parent.name == 'mmlu_distilbert')}
    save_json(output / 'metadata.json', metadata)
    print(output, flush=True)
    return output


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--dataset', type=Path, default=BASE / 'data/evaluation/educational_v1.csv')
    parser.add_argument('--without-ollama', action='store_true')
    parser.add_argument('--limit', type=int)
    parser.add_argument('--summarize-run', type=Path, help='Recompute qualified chapter metrics from saved predictions without model inference.')
    args = parser.parse_args()
    if args.summarize_run:
        summarize_saved_run(args.summarize_run)
    else:
        run(args.dataset, args.without_ollama, args.limit)
