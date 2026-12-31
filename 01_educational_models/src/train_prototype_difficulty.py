"""Subject-aware supervised baselines; validation selection only, immutable outputs."""
import os
os.environ.setdefault('OMP_NUM_THREADS', '2')

import time

import joblib
import pandas as pd
from sklearn.compose import ColumnTransformer
from sklearn.decomposition import TruncatedSVD
from sklearn.ensemble import HistGradientBoostingClassifier
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import FunctionTransformer, OneHotEncoder, StandardScaler
from sklearn.svm import LinearSVC
from threadpoolctl import threadpool_limits

from evaluation_utils import export_metrics, fingerprint, new_run, normalize, save_csv, save_json
from local_config import BASE
from prototype_features import question_structure


def features():
    return ColumnTransformer([
        ('word', TfidfVectorizer(ngram_range=(1, 2), min_df=2, max_features=20000, sublinear_tf=True), 'question'),
        ('char', TfidfVectorizer(analyzer='char_wb', ngram_range=(3, 5), min_df=2, max_features=30000, sublinear_tf=True), 'question'),
        ('subject', OneHotEncoder(handle_unknown='ignore'), ['subject']),
        ('structure', Pipeline([('extract', FunctionTransformer(question_structure)),
                                ('scale', StandardScaler(with_mean=False))]), ['question'])])


def run():
    folder = BASE / 'data/jee/difficulty_splits'
    train_path, val_path = folder / 'train_final.csv', folder / 'validation.csv'
    train, val = pd.read_csv(train_path).fillna(''), pd.read_csv(val_path).fillna('')
    protected = set(val.question.map(normalize))
    train = train[~train.question.map(normalize).isin(protected)].copy()
    output = new_run(BASE / 'results/prototype_v2/supervised_difficulty', 'subject_aware')
    candidates = {
        'subject_structure_lr': Pipeline([('features', features()), ('classifier', LogisticRegression(max_iter=2500, class_weight='balanced', random_state=42))]),
        'subject_structure_svc': Pipeline([('features', features()), ('classifier', LinearSVC(C=.5, class_weight='balanced', random_state=42, max_iter=5000))]),
        'svd_gradient_boosting': Pipeline([('features', features()), ('svd', TruncatedSVD(n_components=80, random_state=42)),
                                          ('classifier', HistGradientBoostingClassifier(max_iter=150, max_leaf_nodes=15, l2_regularization=5, class_weight='balanced', random_state=42))])}
    rows, models = [], {}
    for name, estimator in candidates.items():
        started = time.perf_counter()
        with threadpool_limits(limits=2):
            estimator.fit(train[['question', 'subject']], train.difficulty)
            prediction = estimator.predict(val[['question', 'subject']])
        score = export_metrics(output, name, val.difficulty, prediction, ['Easy', 'Moderate', 'Tough'])
        models[name] = estimator
        rows.append({'model': name, 'accuracy': score['accuracy'], 'macro_f1': score['macro_f1'], 'seconds': time.perf_counter() - started})
        print(rows[-1], flush=True)
    incumbent = joblib.load(BASE / 'models/jee_difficulty_balanced.joblib')
    score = export_metrics(output, 'incumbent', val.difficulty, incumbent.predict(val.question), ['Easy', 'Moderate', 'Tough'])
    rows.append({'model': 'incumbent', 'accuracy': score['accuracy'], 'macro_f1': score['macro_f1']})
    selected = max(rows[:-1], key=lambda r: r['macro_f1'])['model']
    joblib.dump(models[selected], output / 'candidate.joblib')
    save_csv(output / 'validation_comparison.csv', rows)
    save_json(output / 'metadata.json', {'training_rows': len(train), 'validation_rows': len(val), 'seed': 42,
              'train_sha256': fingerprint(train_path), 'validation_sha256': fingerprint(val_path),
              'test_data_read': False, 'selection': 'validation macro F1', 'candidate': selected,
              'deployed': False, 'limitation': 'Training data has no Biology/CS and is JEE-specific; no universal-difficulty claim.'})
    print(output, flush=True)


if __name__ == '__main__':
    run()
