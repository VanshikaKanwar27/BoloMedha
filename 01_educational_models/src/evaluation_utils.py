"""Shared metrics and provenance; failures count as incorrect predictions."""
import csv
import hashlib
import json
from datetime import datetime, timezone
from pathlib import Path

import numpy as np
from sklearn.metrics import accuracy_score, classification_report, confusion_matrix


def normalize(text):
    return ' '.join(str(text).casefold().split())


def fingerprint(path):
    digest = hashlib.sha256()
    with Path(path).open('rb') as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b''):
            digest.update(block)
    return digest.hexdigest()


def new_run(parent, name):
    path = Path(parent) / (name + '_' + datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%S%fZ'))
    path.mkdir(parents=True, exist_ok=False)
    return path


def save_json(path, data):
    Path(path).write_text(json.dumps(data, indent=2, ensure_ascii=False, allow_nan=False), encoding='utf-8')


def save_csv(path, rows):
    if not rows:
        Path(path).write_text('', encoding='utf-8')
        return
    keys = list(dict.fromkeys(k for row in rows for k in row))
    with Path(path).open('w', encoding='utf-8-sig', newline='') as stream:
        writer = csv.DictWriter(stream, fieldnames=keys)
        writer.writeheader()
        writer.writerows(rows)


def metrics(actual, predicted, labels=None):
    actual, predicted = list(actual), list(predicted)
    if not actual:
        return {'n': 0, 'accuracy': None, 'precision_macro': None, 'recall_macro': None, 'macro_f1': None}
    # Score on expected labels; retain error/uncertain columns in the confusion matrix.
    score_labels = sorted(set(actual)) if labels is None else list(labels)
    report = classification_report(actual, predicted, labels=score_labels, output_dict=True, zero_division=0)
    matrix_labels = sorted(set(score_labels) | set(predicted))
    return {'n': len(actual), 'accuracy': float(accuracy_score(actual, predicted)),
            'precision_macro': report['macro avg']['precision'], 'recall_macro': report['macro avg']['recall'],
            'macro_f1': report['macro avg']['f1-score'], 'report': report,
            'confusion_labels': matrix_labels,
            'confusion_matrix': confusion_matrix(actual, predicted, labels=matrix_labels).tolist()}


def latency(values):
    values = list(values)
    return {'n': len(values), 'mean_ms': float(np.mean(values)) if values else None,
            'p50_ms': float(np.percentile(values, 50)) if values else None,
            'p95_ms': float(np.percentile(values, 95)) if values else None}


def export_metrics(output, name, actual, predicted, labels=None):
    result = metrics(actual, predicted, labels)
    save_json(output / f'{name}.json', result)
    if result['n']:
        save_csv(output / f'{name}_confusion.csv', [dict(actual=label, **dict(zip(result['confusion_labels'], row)))
                 for label, row in zip(result['confusion_labels'], result['confusion_matrix'])])
    return result
