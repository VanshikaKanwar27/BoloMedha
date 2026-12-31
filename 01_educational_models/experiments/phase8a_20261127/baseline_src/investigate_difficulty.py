"""Audit fixed splits; compare validation baselines. Never promote or overwrite models."""
import argparse
import itertools
import time
from pathlib import Path

import joblib
import pandas as pd
from sklearn.dummy import DummyClassifier
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.pipeline import FeatureUnion, Pipeline
from sklearn.svm import LinearSVC
from sklearn.metrics.pairwise import cosine_similarity

from evaluation_utils import export_metrics, fingerprint, metrics, new_run, normalize, save_csv, save_json
from classification import predict_difficulty

BASE = Path(__file__).resolve().parents[1]
LABELS = ['Easy', 'Moderate', 'Tough']


def audit_splits(splits, output):
    quality, near_rows = {}, []
    for name, frame in splits.items():
        normalized = frame.question.fillna('').map(normalize)
        quality[name] = {'rows': len(frame), 'labels': frame.difficulty.value_counts().to_dict(),
                         'subjects': frame.subject.value_counts().to_dict(),
                         'empty': int(normalized.eq('').sum()), 'duplicates': int(normalized.duplicated().sum()),
                         'image_markers': int(frame.question.str.contains(r'\[IMAGE\]', case=False, na=False).sum()),
                         'under_30_characters': int(frame.question.str.len().lt(30).sum()),
                         'conflicting_groups': int(frame.assign(norm=normalized).groupby('norm').difficulty.nunique().gt(1).sum())}
    quality['exact_overlap'] = {f'{a}/{b}': len(set(splits[a].question.map(normalize)) & set(splits[b].question.map(normalize)))
                                for a, b in itertools.combinations(splits, 2)}
    quality['shared_source_papers'] = {f'{a}/{b}': len(set(splits[a].source_paper) & set(splits[b].source_paper) - {''})
                                     for a, b in itertools.combinations(splits, 2)}
    # Character similarity flags candidates only, not proof of leakage. Fit on all
    # texts ONLY for the audit; these features never enter model training.
    for heldout in ('validation', 'test'):
        train, other = splits['train'], splits[heldout]
        vectors = TfidfVectorizer(analyzer='char_wb', ngram_range=(3, 5), max_features=50000).fit_transform(
            pd.concat([train.question, other.question]).fillna(''))
        scores = cosine_similarity(vectors[len(train):], vectors[:len(train)])
        for i, row in enumerate(scores):
            j = int(row.argmax())
            if row[j] >= .85:
                near_rows.append({'split': heldout, 'similarity': float(row[j]), 'question': other.iloc[i].question,
                                  'label': other.iloc[i].difficulty, 'train_question': train.iloc[j].question,
                                  'train_label': train.iloc[j].difficulty})
    quality['near_duplicate_threshold'] = .85
    quality['near_duplicate_candidates'] = len(near_rows)
    quality['label_definitions'] = 'Source normalizes easy; moderate/medium/modertae; tough/hard/difficult. No annotator rubric or agreement scores provided.'
    quality['domain_limit'] = 'No Biology or Computer Science training labels; JEE difficulty is not school-grade-independent.'
    save_csv(output / 'near_duplicate_candidates.csv', near_rows)
    save_json(output / 'data_quality.json', quality)
    return quality


def run(include_test=False):
    data = BASE / 'data/jee/difficulty_splits'
    output = new_run(BASE / 'results/difficulty_research', 'comparison')
    paths = {name: data / file for name, file in [('train', 'train_final.csv'), ('validation', 'validation.csv'), ('test', 'test.csv')]}
    splits = {name: pd.read_csv(path).fillna('') for name, path in paths.items()}
    audit_splits(splits, output)
    train, val = splits['train'], splits['validation']
    # Conservative normalized exact contamination guard. No file is modified.
    heldout_text = set(val.question.map(normalize)) | set(splits['test'].question.map(normalize))
    train = train[~train.question.map(normalize).isin(heldout_text)].drop_duplicates('question')
    features = lambda: FeatureUnion([
        ('word', TfidfVectorizer(ngram_range=(1, 2), sublinear_tf=True, max_features=20000)),
        ('char', TfidfVectorizer(analyzer='char_wb', ngram_range=(3, 5), sublinear_tf=True, min_df=2, max_features=30000))])
    models = {'dummy_majority': DummyClassifier(strategy='most_frequent'),
              'word_char_lr_balanced': Pipeline([('features', features()), ('classifier', LogisticRegression(class_weight='balanced', max_iter=2000, random_state=42))]),
              'word_char_svc_balanced': Pipeline([('features', features()), ('classifier', LinearSVC(class_weight='balanced', random_state=42, max_iter=5000))]),
              'word_char_svc': Pipeline([('features', features()), ('classifier', LinearSVC(random_state=42, max_iter=5000))])}
    rows, fitted = [], {}
    for name, model in models.items():
        start = time.perf_counter()
        model.fit(train.question, train.difficulty)
        fit_seconds = time.perf_counter() - start
        fitted[name] = model
        scores = export_metrics(output, name + '_validation', val.difficulty, model.predict(val.question), LABELS)
        rows.append({'model': name, 'validation_accuracy': scores['accuracy'], 'validation_macro_f1': scores['macro_f1'], 'fit_seconds': fit_seconds})
    incumbent_path = BASE / 'models/jee_difficulty_balanced.joblib'
    incumbent = joblib.load(incumbent_path)
    scores = export_metrics(output, 'incumbent_validation', val.difficulty, incumbent.predict(val.question), LABELS)
    rows.append({'model': 'existing_balanced_lr', 'validation_accuracy': scores['accuracy'], 'validation_macro_f1': scores['macro_f1'], 'fit_seconds': None})
    rule_scores = export_metrics(output, 'existing_rule_policy_validation', val.difficulty,
                                 [predict_difficulty(q, incumbent) for q in val.question], LABELS)
    rows.append({'model': 'existing_rule_policy', 'validation_accuracy': rule_scores['accuracy'], 'validation_macro_f1': rule_scores['macro_f1'], 'fit_seconds': None})
    selected = max((r for r in rows if r['model'] in fitted), key=lambda r: r['validation_macro_f1'])['model']
    # Save a research candidate within the run directory only. App keeps incumbent.
    joblib.dump(fitted[selected], output / 'candidate.joblib')
    save_csv(output / 'validation_comparison.csv', rows)
    metadata = {'seed': 42, 'selection': 'validation macro F1; no test-based selection', 'selected_research_candidate': selected,
                'app_model_changed': False, 'training_rows_after_exact_guard': len(train),
                'dataset_sha256': {name: fingerprint(path) for name, path in paths.items()},
                'incumbent_sha256': fingerprint(incumbent_path), 'test_evaluation_requested': include_test}
    if include_test:
        test = splits['test']
        export_metrics(output, 'existing_rule_policy_test', test.difficulty,
                       [predict_difficulty(q, incumbent) for q in test.question], LABELS)
        export_metrics(output, 'dummy_majority_test', test.difficulty,
                       fitted['dummy_majority'].predict(test.question), LABELS)
        for name, model in [('incumbent', incumbent), ('validation_selected_candidate', fitted[selected])]:
            prediction = model.predict(test.question)
            export_metrics(output, name + '_test', test.difficulty, prediction, LABELS)
            predictions = test.assign(predicted_difficulty=prediction)
            predictions.to_csv(output / (name + '_test_predictions.csv'), index=False)
            for subject, group in predictions.groupby('subject'):
                export_metrics(output, name + '_test_' + subject, group.difficulty, group.predicted_difficulty, LABELS)
        metadata['test_caveat'] = 'Previously used historical test set; diagnostic reproduction, not a new blind test.'
    save_json(output / 'metadata.json', metadata)
    print(output, flush=True)
    print(pd.DataFrame(rows).to_string(index=False), flush=True)
    return output


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--include-historical-test', action='store_true')
    run(parser.parse_args().include_historical_test)
