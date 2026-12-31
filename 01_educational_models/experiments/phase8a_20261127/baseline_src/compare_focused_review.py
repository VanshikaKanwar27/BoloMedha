"""Final focused development experiment; never reads the frozen held-out set."""
import time
import pandas as pd
from chapter_taxonomy import CHAPTERS
from classification import SUBJECTS
from evaluation_utils import export_metrics, fingerprint, new_run, save_csv, save_json
from focused_review import review_difficulty, review_shortlist
from local_config import BASE
from ollama_client import OllamaClient
from taxonomy_retrieval import TaxonomyRetriever


def main():
    dataset = BASE / 'data/evaluation/educational_v1.csv'
    frame = pd.read_csv(dataset).fillna('')
    output = new_run(BASE / 'results/prototype_v2/development', 'focused')
    meta = {'split': 'development', 'heldout_read': False, 'dataset_sha256': fingerprint(dataset),
            'code_sha256': fingerprint(BASE / 'src/focused_review.py'), 'completed': False}
    save_json(output / 'metadata.json', meta)
    client = OllamaClient()
    retrieval = {s: TaxonomyRetriever(s, CHAPTERS[s]) for s in ('Chemistry', 'Biology')}
    rows = []
    for source in frame.to_dict('records'):
        row = dict(source)
        start = time.perf_counter()
        try:
            decision = review_difficulty(row['question'], row['subject'], client)
            row.update(predicted_difficulty=decision['difficulty'], difficulty_reason=decision['reason'], scope=decision['scope'])
        except Exception as exc:
            row.update(predicted_difficulty='ERROR', error=str(exc))
        if row['subject'] in retrieval:
            try:
                chapter, ranks = review_shortlist(row['question'], row['subject'], CHAPTERS[row['subject']], client, retrieval[row['subject']])
                row.update(predicted_chapter=chapter, retrieval_chapter=ranks[0][0])
            except Exception as exc:
                row.update(predicted_chapter='ERROR', error=str(exc))
        row['latency_ms'] = (time.perf_counter() - start) * 1000
        rows.append(row)
        save_csv(output / 'predictions.csv', rows)
        print(f"{len(rows)}/60 {row['id']} {row['predicted_difficulty']} {row.get('predicted_chapter', '')}", flush=True)
    summary = {'difficulty': export_metrics(output, 'difficulty', [r['difficulty'] for r in rows], [r['predicted_difficulty'] for r in rows])}
    for subject in SUBJECTS:
        group = [r for r in rows if r['subject'] == subject]
        summary[subject] = {'difficulty': export_metrics(output, 'difficulty_' + subject.replace(' ', '_'), [r['difficulty'] for r in group], [r['predicted_difficulty'] for r in group])}
        if subject in retrieval:
            summary[subject]['chapter'] = export_metrics(output, 'chapter_' + subject, [r['chapter'] for r in group], [r['predicted_chapter'] for r in group])
    save_json(output / 'summary.json', summary)
    meta['completed'] = True
    save_json(output / 'metadata.json', meta)
    print(output, flush=True)


if __name__ == '__main__':
    main()
