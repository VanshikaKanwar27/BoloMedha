"""Development comparison only. Does not read the frozen held-out set."""
import argparse
import time

import joblib
import pandas as pd

from chapter_taxonomy import CHAPTERS
from classification import MODEL_FILES, SUBJECTS
from evaluation_utils import export_metrics, fingerprint, new_run, save_csv, save_json
from local_config import BASE
from ollama_client import OllamaClient
from rubric_classifier import review_question


def run(screen=False, candidate='concept_label'):
    if candidate == 'concept_label':
        from concept_label_classifier import review_question
        candidate_file = BASE / 'src/concept_label_classifier.py'
    else:
        from rubric_classifier import review_question
        candidate_file = BASE / 'src/rubric_classifier.py'
    dataset = BASE / 'data/evaluation/educational_v1.csv'
    frame = pd.read_csv(dataset).fillna('')
    if screen:
        frame = frame.groupby(['subject', 'difficulty'], sort=False).head(2)
    output = new_run(BASE / 'results/prototype_v2/development', candidate)
    client = OllamaClient()
    math = joblib.load(BASE / 'models' / MODEL_FILES['mathematics'])
    physics = joblib.load(BASE / 'models' / MODEL_FILES['physics'])
    difficulty = joblib.load(BASE / 'models' / MODEL_FILES['difficulty'])
    rows = []
    meta = {'split': 'development', 'dataset_sha256': fingerprint(dataset),
              'screen': screen, 'n': len(frame), 'heldout_read': False, 'completed': False,
              'candidate': candidate, 'candidate_code_sha256': fingerprint(candidate_file)}
    save_json(output / 'metadata.json', meta)
    for source in frame.to_dict('records'):
        start = time.perf_counter()
        labels = tuple(str(x) for x in (math if source['subject'] == 'Mathematics' else physics).classes_) if source['subject'] in ('Mathematics', 'Physics') else CHAPTERS[source['subject']]
        row = dict(source)
        try:
            result = review_question(source['question'], source['subject'], labels, client)
            row.update(predicted_chapter=result['chapter'], predicted_difficulty=result['difficulty'],
                       concept=result['concept'], difficulty_reason=result['difficulty_reason'], scope=result.get('scope', 'educational'), error='')
        except Exception as exc:
            row.update(predicted_chapter='ERROR', predicted_difficulty='ERROR', error=str(exc))
        row['raw_difficulty'] = str(difficulty.predict([source['question']])[0])
        row['latency_ms'] = (time.perf_counter() - start) * 1000
        rows.append(row)
        save_csv(output / 'predictions.csv', rows)
        print(f"{len(rows)}/{len(frame)} {row['id']} | {row['predicted_chapter']} | {row['predicted_difficulty']}", flush=True)
    scores = {}
    for name, actual, predicted in [('chapter', 'chapter', 'predicted_chapter'), ('difficulty', 'difficulty', 'predicted_difficulty'), ('raw_difficulty', 'difficulty', 'raw_difficulty')]:
        scores[name] = export_metrics(output, name, [r[actual] for r in rows], [r[predicted] for r in rows])
        for subject in SUBJECTS:
            group = [r for r in rows if r['subject'] == subject]
            export_metrics(output, name + '_' + subject.replace(' ', '_'), [r[actual] for r in group], [r[predicted] for r in group])
    save_json(output / 'summary.json', scores)
    meta['completed'] = True
    save_json(output / 'metadata.json', meta)
    print(output, flush=True)
    print({name: (score['accuracy'], score['macro_f1']) for name, score in scores.items()}, flush=True)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--screen', action='store_true')
    parser.add_argument('--candidate', choices=['concept_label', 'concept_id'], default='concept_label')
    args = parser.parse_args()
    run(args.screen, args.candidate)
