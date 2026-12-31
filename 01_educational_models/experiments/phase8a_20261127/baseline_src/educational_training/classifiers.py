"""Fixed candidate experiments; no test-based selection or model promotion."""
import argparse
from collections import Counter
import json
from pathlib import Path
import time

from annotation_data import SUBJECTS
from .ingestion import load_prepared
from .rights import sha, within, write_json

ALTERNATIVES = ('word_lr', 'char_lr', 'word_svc', 'char_svc')


def gate(rows, task, subject=''):
    """The five-subject production candidate cannot fall back to two labels."""
    if task not in ('subject','chapter','difficulty','exam','source_subject_diagnostic'):
        raise ValueError('Unknown training task.')
    field = 'subject' if task == 'source_subject_diagnostic' else 'chapter_id' if task == 'chapter' else 'exam_type' if task == 'exam' else task
    selected = [r for r in rows if r['split'] in ('train','validation') and not r['quality_flags']
                and (not subject or r['subject'] == subject) and r.get(field)]
    if task not in ('subject','source_subject_diagnostic'):
        selected = [r for r in selected if r.get('label_provenance',{}).get(field) in
                    ('publisher_explicit_item_label','educator_verified')]
    labels = set(r[field] for r in selected)
    expected = set(SUBJECTS) if task == 'subject' else {'Easy','Moderate','Tough'} if task == 'difficulty' else {'Foundation','NCERT/Board','JEE','NEET','Olympiad'} if task == 'exam' else labels
    errors = []
    if len(expected) < 2: errors.append('fewer_than_two_reliable_classes')
    distributions = {}
    for split, minimum in [('train',20),('validation',10)]:
        subset = [r for r in selected if r['split'] == split]
        distribution = Counter(r[field] for r in subset); distributions[split] = dict(distribution)
        for label in expected:
            if distribution[label] < minimum: errors.append(split+'_insufficient:'+label)
    if task != 'source_subject_diagnostic':
        if any(not r.get('source_paper_id') for r in selected): errors.append('paper_independence_not_established')
        if any(len({r['source'] for r in selected if r[field]==label}) < 2 for label in labels):
            errors.append('source_generalization_not_supported')
    if task == 'source_subject_diagnostic' and labels != {'Mathematics','Computer Science'}:
        errors.append('diagnostic_requires_the_two_declared_publisher_domains')
    return selected, dict(allowed=not errors, errors=sorted(set(errors)), target=field,
        distributions=distributions, required_labels=sorted(expected),
        scope='Two-source/two-subject diagnostic only; source style and subject are confounded.' if task=='source_subject_diagnostic' else 'Full candidate gates; no partial-class fallback.')


def pipeline(name):
    from sklearn.feature_extraction.text import TfidfVectorizer
    from sklearn.linear_model import LogisticRegression
    from sklearn.pipeline import Pipeline
    from sklearn.svm import LinearSVC
    if name not in ALTERNATIVES: raise ValueError('Unknown fixed candidate.')
    char = name.startswith('char')
    vectorizer = TfidfVectorizer(analyzer='char_wb' if char else 'word',
        ngram_range=(3,5) if char else (1,2), max_features=12000, sublinear_tf=True)
    estimator = (LinearSVC(class_weight='balanced', random_state=42, max_iter=2000)
        if name.endswith('svc') else LogisticRegression(class_weight='balanced', random_state=42, max_iter=1000))
    return Pipeline([('tfidf',vectorizer),('classifier',estimator)])


def metrics(truth, predicted, labels):
    from sklearn.metrics import accuracy_score, classification_report, confusion_matrix, precision_recall_fscore_support
    p,r,f,_ = precision_recall_fscore_support(truth,predicted,labels=labels,average='macro',zero_division=0)
    confusion_labels=sorted(set(labels)|set(truth)|set(predicted))
    return dict(n=len(truth),accuracy=float(accuracy_score(truth,predicted)), macro_precision=float(p),
        macro_recall=float(r),macro_f1=float(f), labels=labels,
        confusion_labels=confusion_labels,
        confusion_matrix=confusion_matrix(truth,predicted,labels=confusion_labels).tolist(),
        per_class=classification_report(truth,predicted,labels=labels,output_dict=True,zero_division=0))


def run(prepared, output, task='subject', subject=''):
    import joblib
    import psutil
    from importlib.metadata import version
    rows, data = load_prepared(prepared)
    selected, checks = gate(rows, task, subject)
    output=within(output);output.mkdir(parents=True,exist_ok=False)
    result=dict(task=task,subject=subject,status='blocked',checks=checks,candidates=[],production_changed=False,
        dataset_sha256=data['records_sha256'], seed=42,
        configuration=dict(candidates=ALTERNATIVES,max_features=12000,class_weight='balanced',test_per_subject=100),
        versions={n:version(n) for n in ('scikit-learn','numpy','scipy','joblib')},
        implementation_sha256=sha(Path(__file__).read_bytes()),
        qualification='Publisher-domain source-label agreement only. Not independent educator accuracy, NCERT coverage, or comparison with the historical 91.91%.')
    write_json(output/'results.json',result)
    if not checks['allowed']: return result
    field=checks['target'];labels=checks['required_labels']
    train=[r for r in selected if r['split']=='train'];validation=[r for r in selected if r['split']=='validation']
    # Reserve fixed test IDs before training; only the validation-selected winner
    # gets one test evaluation. Never tune or rank candidates on these outcomes.
    test=[]
    for label in labels:
        test.extend(sorted([r for r in rows if r['split']=='test' and r.get(field)==label],
                           key=lambda r:sha(('test42|'+r['question_id']).encode()))[:100])
    write_json(output/'frozen_protocol.json',dict(test_ids=[r['question_id'] for r in test],
        selection='Highest validation macro F1, deterministic declared order on ties; one test evaluation of selected candidate.',
        test_status='Publisher official test subset, source-overlap style risk; not educator gold.'))
    process=psutil.Process()
    truth=[r[field] for r in validation]
    majority=Counter(r[field] for r in train).most_common(1)[0][0]
    result['majority_validation']=metrics(truth,[majority]*len(truth),labels)
    models={}
    for name in ALTERNATIVES:
        model=pipeline(name);start=time.perf_counter();cpu=process.cpu_times();rss=process.memory_info().rss
        model.fit([r['question'] for r in train],[r[field] for r in train])
        training_seconds=time.perf_counter()-start
        start=time.perf_counter();predicted=model.predict([r['question'] for r in validation]).tolist()
        inference_seconds=time.perf_counter()-start
        path=output/(name+'.joblib');joblib.dump(model,path)
        row=dict(name=name,validation=metrics(truth,predicted,labels),training_seconds=training_seconds,
            inference_ms_per_item=inference_seconds*1000/len(validation),model_bytes=path.stat().st_size,
            artifact_sha256=sha(path.read_bytes()),artifact=str(path),
            cpu_seconds=process.cpu_times().user+process.cpu_times().system-cpu.user-cpu.system,
            rss_before_bytes=rss,rss_after_bytes=process.memory_info().rss,
            memory_measurement='Process RSS endpoints, not peak memory',
            validation_predictions=[dict(id=r['question_id'],expected=y,predicted=p) for r,y,p in zip(validation,truth,predicted)])
        result['candidates'].append(row);models[name]=model
        write_json(output/'results.json',result)
        print(name,round(training_seconds,3),'seconds',row['validation']['macro_f1'],flush=True)
    winner=max(result['candidates'],key=lambda r:r['validation']['macro_f1'])
    result['selected']=winner['name']
    if test:
        start=time.perf_counter();predicted=models[winner['name']].predict([r['question'] for r in test]).tolist()
        result['selected_test']=dict(metrics=metrics([r[field] for r in test],predicted,labels),
            inference_ms_per_item=(time.perf_counter()-start)*1000/len(test),
            predictions=[dict(id=r['question_id'],expected=r[field],predicted=p) for r,p in zip(test,predicted)])
    result['status']='trained_diagnostic_not_for_production' if task=='source_subject_diagnostic' else 'trained_candidate_not_promoted'
    write_json(output/'results.json',result)
    return result


if __name__ == '__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--prepared',required=True);p.add_argument('--output',required=True)
    p.add_argument('--task',choices=['subject','chapter','difficulty','exam','source_subject_diagnostic'],default='subject')
    p.add_argument('--subject',default='');a=p.parse_args()
    run(a.prepared,a.output,a.task,a.subject)
