"""Opt-in candidate comparisons using the pinned annotation/exposure gates.

No test evaluation, downloads, production writes or automatic promotion. A
blocked run records why; it never falls back to the exposed historical splits.
"""
import argparse
from contextlib import contextmanager
from dataclasses import asdict
from importlib.metadata import version
import json
from pathlib import Path
import platform
import sqlite3
import time
import warnings

from annotation_data import ROOT, REPORT, SUBJECTS, digest, load_release
from annotation_store import ReviewError, ReviewStore
from evaluation_utils import metrics
from training_baseline import TrainingConfig, select_candidates, target, validate_training_data

EXPERIMENTS = ROOT / '01_educational_models/experiments'
ALTERNATIVES = ('word_lr', 'word_svc', 'char_lr')


class ReadOnlyReviews(ReviewStore):
    """Reuse approval validation without creating tables or changing the DB."""
    def __init__(self, path, data):
        self.path, self.data = Path(path).resolve(), data
        with self.connect() as db:
            row = db.execute("SELECT value FROM metadata WHERE key='release'").fetchone()
            if not row or row[0] != data.fingerprint:
                raise ReviewError('Database belongs to a different pinned release.')

    @contextmanager
    def connect(self):
        db = sqlite3.connect(self.path.as_uri() + '?mode=ro', uri=True, timeout=10)
        db.row_factory = sqlite3.Row
        try:
            yield db
        finally:
            db.close()


def experiment_directory(path):
    path = Path(path).resolve()
    if path == EXPERIMENTS.resolve() or not path.is_relative_to(EXPERIMENTS.resolve()):
        raise ValueError('Use a new subdirectory of 01_educational_models/experiments.')
    path.mkdir(parents=True, exist_ok=False)
    return path


def write_json(path, value):
    Path(path).write_text(json.dumps(value, indent=2, ensure_ascii=False,
                                   allow_nan=False, default=str), encoding='utf-8')


def candidate_pipeline(name, config):
    from sklearn.feature_extraction.text import TfidfVectorizer
    from sklearn.linear_model import LogisticRegression
    from sklearn.pipeline import Pipeline
    from sklearn.svm import LinearSVC
    if name not in ALTERNATIVES:
        raise ValueError('Unsupported candidate.')
    vectorizer = TfidfVectorizer(
        analyzer='char_wb' if name == 'char_lr' else 'word',
        ngram_range=(3, 5) if name == 'char_lr' else (1, 2),
        sublinear_tf=True, min_df=config.min_df, max_features=config.max_features)
    classifier = (LinearSVC(C=config.C, class_weight='balanced',
                          random_state=config.seed, max_iter=config.max_iter)
                  if name == 'word_svc' else LogisticRegression(
                      C=config.C, class_weight='balanced', solver='lbfgs',
                      random_state=config.seed, max_iter=config.max_iter))
    return Pipeline([('tfidf', vectorizer), ('classifier', classifier)])


def compare_candidates(data, store, config, output):
    """Revalidate pinned rows before any fit; validation is selection-only."""
    rows, excluded = select_candidates(data, config, store)
    checks = validate_training_data(rows, config, data)
    output = experiment_directory(output)
    snapshot = output / 'selected_inputs.jsonl'
    snapshot.write_text(''.join(json.dumps(r, ensure_ascii=False, sort_keys=True) + '\n'
                                for r in rows), encoding='utf-8')
    result = dict(status='blocked', config=asdict(config), checks=checks,
        excluded=excluded, release_fingerprint=data.fingerprint,
        selected_input_sha256=digest(snapshot), seed=config.seed,
        python=platform.python_version(), dependency_versions={
            name:version(name) for name in ('scikit-learn', 'numpy', 'scipy', 'joblib')},
        implementation_sha256={name:digest(Path(__file__).with_name(name)) for name in
            ('phase6_experiments.py', 'training_baseline.py', 'annotation_data.py', 'annotation_store.py')},
        candidates=[], production_changed=False, automatic_promotion=False,
        selection='Compare fixed candidates on permitted validation only; no test access.',
        qualification='Source/provisional-label agreement is not educator-verified accuracy.',
        transformer_training='Not attempted: requires sufficient permitted multi-class data and a reported resource budget.',
        subject_aware_difficulty='Not attempted: no permitted difficulty labels. A future comparison must use predicted subjects on validation, not oracle subjects.')
    write_json(output / 'config.json', asdict(config))
    write_json(output / 'results.json', result)
    if not checks['allowed']:
        return result
    import joblib
    import psutil
    from sklearn.exceptions import ConvergenceWarning
    process = psutil.Process()
    train = [r for r in rows if r['proposed_role']=='train_pending_review']
    validation = [r for r in rows if r['proposed_role']=='validation_pending_review']
    texts, truth = [r['question'] for r in validation], [target(r, config) for r in validation]
    for name in ALTERNATIVES:
        model = candidate_pipeline(name, config)
        start = time.perf_counter()
        cpu_start = process.cpu_times()
        rss_before = process.memory_info().rss
        try:
            with warnings.catch_warnings(record=True) as caught:
                warnings.simplefilter('always', ConvergenceWarning)
                model.fit([r['question'] for r in train], [target(r, config) for r in train])
            training_seconds = time.perf_counter()-start
            start = time.perf_counter()
            predicted = model.predict(texts).tolist()
            inference_seconds = time.perf_counter()-start
            path = output / (name + '.joblib')
            joblib.dump(model, path)
            cpu = process.cpu_times()
            result['candidates'].append(dict(name=name,
                metrics=metrics(truth, predicted, sorted(model.classes_)),
                predictions=[dict(question_id=r['question_id'], expected=y, predicted=p)
                             for r,y,p in zip(validation, truth, predicted)],
                training_seconds=training_seconds, inference_seconds=inference_seconds,
                mean_inference_ms=1000*inference_seconds/len(texts),
                cpu_seconds=cpu.user+cpu.system-cpu_start.user-cpu_start.system,
                rss_before_bytes=rss_before, rss_after_bytes=process.memory_info().rss,
                memory_measurement='RSS endpoints, not peak training memory',
                preprocessing=model['tfidf'].get_params(deep=False),
                hyperparameters=model['classifier'].get_params(deep=False),
                label_mapping=list(map(str,model.classes_)), path=str(path),
                size_bytes=path.stat().st_size, sha256=digest(path),
                convergence_warnings=[str(w.message) for w in caught],
                compatibility='predict/predict_proba depend on estimator. Chapter IDs require a display-name adapter; no automatic production compatibility or promotion.'))
        except Exception as exc:
            result['candidates'].append(dict(name=name, error=str(exc), status='failed'))
        result['status']='compared_not_promoted'
        write_json(output / 'results.json', result)
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--task', choices=['subject','chapter','difficulty'], required=True)
    parser.add_argument('--subject', default='')
    parser.add_argument('--label-mode', choices=['gold','provisional'], default='gold')
    parser.add_argument('--database', type=Path, default=REPORT/'annotation/reviews.sqlite3')
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    data = load_release()
    store = ReadOnlyReviews(args.database, data)
    result = compare_candidates(data, store, TrainingConfig(
        args.task, args.subject, args.label_mode), args.output)
    print(json.dumps(dict(status=result['status'], checks=result['checks']), indent=2))
    if result['status']=='blocked':
        raise SystemExit(2)


if __name__=='__main__':
    main()
