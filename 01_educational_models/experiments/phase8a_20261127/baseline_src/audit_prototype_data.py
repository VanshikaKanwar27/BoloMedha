"""Data readiness and taxonomy retrieval diagnostics; no held-out inference."""
import csv
from collections import Counter

from chapter_taxonomy import CHAPTERS, DESCRIPTIONS
from evaluation_utils import fingerprint, new_run, save_csv, save_json
from local_config import BASE
from taxonomy_retrieval import TaxonomyRetriever


def read(path):
    with path.open(encoding='utf-8-sig', newline='') as stream:
        return list(csv.DictReader(stream))


def run():
    output = new_run(BASE / 'results/prototype_v2/data_readiness', 'audit')
    groups = {
        'difficulty_train': BASE / 'data/jee/difficulty_splits/train_final.csv',
        'biology_resolved': BASE / 'data/expanded/external_sources/neet_biology_resolved.csv',
        'chemistry_suggestions': BASE / 'data/expanded/chemistry/chemistry_v4_reviewed_suggestions.csv',
        'chemistry_fresh': BASE / 'data/expanded/chemistry/chemistry_v6_fresh_manual_review.csv',
        'expanded_candidates': BASE / 'data/expanded/robovaani_training_candidates.csv'}
    stats = {}
    for name, path in groups.items():
        rows = read(path)
        stats[name] = {'rows': len(rows), 'sha256': fingerprint(path),
                       'fields': {key: dict(Counter(r.get(key, '') for r in rows)) for key in
                                  ('subject', 'difficulty', 'review_status', 'chapter_label_correct', 'question_text_complete') if rows and key in rows[0]}}
        if rows and 'chapter' in rows[0]:
            stats[name]['missing_chapter_labels'] = sum(not r['chapter'].strip() for r in rows)
    stats['conclusion'] = {'biology': '759 rows have no chapter labels and pending review.',
        'chemistry': 'AI suggestions are not expert labels; fresh manual review is blank. No approved supervised chapter training set.',
        'difficulty': 'No Biology or CS examples. Source JEE annotations and Class 11-12 rubric are different targets.',
        'collection_needed': 'For each subject: at least 50 complete educator-labelled questions at each of Easy/Moderate/Tough (750 initial labels), two independent raters, solutions and grade/prerequisite notes. Include every chapter; hold out templates/source groups before training. Biology also needs adjudicated chapter labels for the 759 available questions; Chemistry needs completion/label adjudication before reuse.'}
    save_json(output / 'data_readiness.json', stats)
    dev = read(BASE / 'data/evaluation/educational_v1.csv')
    rows = []
    for subject in ('Mathematics', 'Physics', 'Chemistry', 'Biology', 'Computer Science'):
        labels = tuple(DESCRIPTIONS[subject]) if subject in ('Mathematics', 'Physics') else CHAPTERS[subject]
        retriever = TaxonomyRetriever(subject, labels)
        for row in [r for r in dev if r['subject'] == subject]:
            ranked = retriever.rank(row['question'])
            rows.append({'id': row['id'], 'subject': subject, 'expected': row['chapter'], 'top1': ranked[0][0],
                         'correct_top1': ranked[0][0] == row['chapter'],
                         'gold_in_top4': row['chapter'] in [label for label, _ in ranked[:4]], 'top4': ' | '.join(label for label, _ in ranked[:4])})
    save_csv(output / 'retrieval_development.csv', rows)
    print({name: {'top1': sum(r['correct_top1'] for r in rows if r['subject'] == name) / 12,
                 'top4_coverage': sum(r['gold_in_top4'] for r in rows if r['subject'] == name) / 12}
           for name in ('Mathematics', 'Physics', 'Chemistry', 'Biology', 'Computer Science')}, flush=True)
    print(output, flush=True)


if __name__ == '__main__':
    run()
