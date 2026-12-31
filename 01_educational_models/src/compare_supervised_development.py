"""Compare an already-trained candidate on development data; never fit or read test."""
import argparse
from pathlib import Path

import joblib
import pandas as pd

from classification import SUBJECTS
from evaluation_utils import export_metrics, fingerprint, new_run, save_csv, save_json
from local_config import BASE


def main(candidate_path):
    dataset = BASE / 'data/evaluation/educational_v1.csv'
    frame = pd.read_csv(dataset).fillna('')
    candidate = joblib.load(candidate_path)
    incumbent = joblib.load(BASE / 'models/jee_difficulty_balanced.joblib')
    frame['candidate'] = candidate.predict(frame[['question', 'subject']])
    frame['incumbent'] = incumbent.predict(frame.question)
    output = new_run(BASE / 'results/prototype_v2/development', 'supervised')
    results = {}
    for name in ('candidate', 'incumbent'):
        results[name] = export_metrics(output, name, frame.difficulty, frame[name], ['Easy', 'Moderate', 'Tough'])
        for subject in SUBJECTS:
            group = frame[frame.subject == subject]
            export_metrics(output, name + '_' + subject.replace(' ', '_'), group.difficulty, group[name], ['Easy', 'Moderate', 'Tough'])
    save_csv(output / 'predictions.csv', frame.to_dict('records'))
    save_json(output / 'summary.json', results)
    save_json(output / 'metadata.json', {'candidate_sha256': fingerprint(candidate_path), 'dataset_sha256': fingerprint(dataset),
              'fit_performed': False, 'test_read': False, 'split': 'development',
              'limitation': 'No Biology/CS training; subject features use gold subjects in this comparison.'})
    print({name: (score['accuracy'], score['macro_f1']) for name, score in results.items()})
    print(output)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--candidate', type=Path, required=True)
    main(parser.parse_args().candidate)
