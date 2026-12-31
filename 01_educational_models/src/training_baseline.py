"""Opt-in, separate TF-IDF baseline; fail closed on labels or split violations.

No import-time fitting, test-set evaluation, production checkpoint writes, Qwen
calls or implicit provisional-to-gold conversion. Run --help for CLI options.
"""
import argparse
import json
import math
import platform
from importlib.metadata import version
from collections import Counter
from dataclasses import asdict, dataclass
from pathlib import Path

from annotation_data import (DIFFICULTIES,HARD_FLAGS,REPORT,ROLES,SUBJECTS,digest,
                             json_text,load_release,validate_boundaries)
from annotation_store import ReviewStore


@dataclass(frozen=True)
class TrainingConfig:
    task: str = 'subject'
    subject: str = ''
    label_mode: str = 'gold'
    seed: int = 42
    min_df: int = 1
    max_features: int = 12000
    max_iter: int = 1000
    C: float = 1.0

    def __post_init__(self):
        if self.task not in ('subject','chapter','difficulty'): raise ValueError('Unsupported task.')
        if self.label_mode not in ('gold','provisional'): raise ValueError('Explicit label mode required.')
        if self.task=='chapter' and self.subject not in SUBJECTS: raise ValueError('Chapter task requires a supported subject.')
        if self.task!='chapter' and self.subject: raise ValueError('Subject filtering is only supported for chapter tasks.')
        if type(self.seed) is not int or any(type(v) is not int or v<1 for v in (self.min_df,self.max_features,self.max_iter)) or not math.isfinite(self.C) or self.C<=0:
            raise ValueError('Invalid reproducible training configuration.')


def target(row,config):
    return row.get('chapter_id' if config.task=='chapter' else config.task,'')


def expected_labels(data,config):
    if config.task=='subject': return set(SUBJECTS)
    if config.task=='difficulty': return set(DIFFICULTIES)
    return {key for key,row in data.taxonomy.items() if row['subject']==config.subject}


def select_candidates(data,config,store=None):
    if config.label_mode=='gold':
        rows = store.approved_records() if store else []
    else:
        rows = list(data.records.values())
    excluded = Counter()
    selected = []
    for row in rows:
        if row['proposed_role'] not in ROLES[:2]:
            excluded['protected_or_test_not_for_training_selection'] += 1
            continue
        if row.get('protected_reasons'):
            excluded['protected'] += 1
            continue
        if config.subject and row['subject'] != config.subject: continue
        if not target(row,config): excluded['target_missing'] += 1; continue
        if HARD_FLAGS.intersection(row.get('quality_flags',[])):
            excluded['incomplete_or_ambiguous_context'] += 1
            continue
        if config.label_mode=='provisional' and 'source_id_text_or_choice_collision' in row.get('quality_flags',[]):
            excluded['source_identity_collision'] += 1
            continue
        if config.label_mode=='provisional' and 'source_options_not_preserved' in row.get('quality_flags',[]):
            excluded['standalone_completeness_not_educator_reviewed'] += 1
            continue
        selected.append(row)
    return selected,dict(excluded)


def validate_training_data(rows,config,data):
    """All records must be traceable to pinned source IDs and assigned roles."""
    errors = []
    ids = set()
    for row in rows:
        key = row.get('question_id')
        if key not in data.records: errors.append('unknown_source_question'); continue
        source = data.records[key]
        if key in ids: errors.append('duplicate_question_id')
        ids.add(key)
        for field in ('question','choices','family_group_id','leakage_group_id','proposed_role','prior_training_exposure'):
            if row.get(field) != source.get(field): errors.append('source_content_or_split_modified:'+field)
        if source['proposed_role'] not in ROLES[:2] or source.get('protected_reasons'):
            errors.append('protected_or_test_record')
        if HARD_FLAGS.intersection(source.get('quality_flags',[])): errors.append('source_context_unrecovered')
        if row.get('quality_flags') and HARD_FLAGS.intersection(row['quality_flags']): errors.append('incomplete_context')
        if config.label_mode=='gold' and (row.get('gold') is not True or row.get('verification_status')!='educator_verified' or not row.get('approval_event_id')):
            errors.append('unsigned_or_provisional_gold')
        if config.label_mode=='provisional' and target(row,config) != target(source,config): errors.append('provisional_label_modified')
    try: validate_boundaries(rows)
    except ValueError as exc: errors.append('leakage:'+str(exc))
    train = [r for r in rows if r['proposed_role']=='train_pending_review']
    validation = [r for r in rows if r['proposed_role']=='validation_pending_review']
    required = expected_labels(data,config)
    for name,subset in [('train',train),('validation',validation)]:
        labels = Counter(target(r,config) for r in subset)
        if not subset: errors.append(name+'_empty')
        if len(labels)<2: errors.append(name+'_fewer_than_two_classes')
        if set(labels)-required: errors.append(name+'_invalid_label')
        if required-set(labels): errors.append(name+'_missing_required_classes')
        if name=='train' and any(n<2 for n in labels.values()): errors.append('train_class_fewer_than_two_examples')
    if any(not r.get('paper_independence_verified') or not r.get('source_papers') for r in validation):
        errors.append('validation_paper_independence_unverified')
    return dict(allowed=not errors,errors=sorted(set(errors)),train_rows=len(train),validation_rows=len(validation),
        train_distribution=dict(Counter(target(r,config) for r in train)),
        validation_distribution=dict(Counter(target(r,config) for r in validation)),required_labels=sorted(required),
        caveat='Minimum representation gates are not proof of sufficient statistical power. Provisional agreement is not independent accuracy.')


def fit_baseline(train,validation,config):
    """Caller must validate before fitting; tests use explicitly synthetic fixtures."""
    from sklearn.feature_extraction.text import TfidfVectorizer
    from sklearn.linear_model import LogisticRegression
    from sklearn.metrics import accuracy_score,f1_score,confusion_matrix
    from sklearn.pipeline import Pipeline
    model = Pipeline([('tfidf',TfidfVectorizer(ngram_range=(1,2),min_df=config.min_df,
        max_features=config.max_features,sublinear_tf=True)),('classifier',LogisticRegression(
        random_state=config.seed,class_weight='balanced',solver='lbfgs',C=config.C,max_iter=config.max_iter))])
    model.fit([r['question'] for r in train],[target(r,config) for r in train])
    truth = [target(r,config) for r in validation]
    predicted = model.predict([r['question'] for r in validation]).tolist()
    labels = list(map(str,model.classes_))
    return model,dict(n=len(truth),accuracy=accuracy_score(truth,predicted),
        macro_f1=f1_score(truth,predicted,average='macro',zero_division=0),labels=labels,
        confusion_matrix=confusion_matrix(truth,predicted,labels=labels).tolist(),predictions=predicted,
        label_status=config.label_mode,interpretation='Educator-reviewed validation only' if config.label_mode=='gold' else 'Provisional-label validation agreement only; not independent accuracy')


def run_experiment(data,store,config,output):
    import sklearn
    output = Path(output).resolve()
    allowed_root = (REPORT/'experiments').resolve()
    if not output.is_relative_to(allowed_root): raise ValueError('Experiments must stay in the separate Phase 3B experiments directory.')
    if output.exists(): raise ValueError('Experiment exists; use a new run name. No overwrites.')
    rows,excluded = select_candidates(data,config,store)
    checks = validate_training_data(rows,config,data)
    output.mkdir(parents=True,exist_ok=False)
    snapshot = output/'selected_inputs.jsonl'
    snapshot.write_text(''.join(json_text(r)+'\n' for r in rows),encoding='utf-8')
    result = dict(status='blocked' if not checks['allowed'] else 'trained_not_deployed',config=asdict(config),
        checks=checks,excluded=excluded,release_fingerprint=data.fingerprint,
        python=platform.python_version(),sklearn=sklearn.__version__,
        dependency_versions={name:version(name) for name in ('numpy','scipy','joblib')},
        input_snapshot_sha256=digest(snapshot),
        implementation_sha256={name:digest(Path(__file__).parent/name) for name in
            ('training_baseline.py','annotation_data.py','annotation_store.py')},
        input_ids=[r['question_id'] for r in rows],production_changed=False,
        baseline_comparison='Not attempted: no matched independent evaluation and identical label-space comparison established.')
    (output/'config.json').write_text(json_text(asdict(config)),encoding='utf-8')
    result['configuration_sha256'] = digest(output/'config.json')
    if checks['allowed']:
        import joblib
        train = [r for r in rows if r['proposed_role']=='train_pending_review']
        validation = [r for r in rows if r['proposed_role']=='validation_pending_review']
        model,metrics = fit_baseline(train,validation,config)
        joblib.dump(model,output/'baseline.joblib')
        result.update(metrics=metrics,artifact_sha256=digest(output/'baseline.joblib'))
    (output/'results.json').write_text(json.dumps(result,indent=2,ensure_ascii=False),encoding='utf-8')
    print(json.dumps({k:v for k,v in result.items() if k!='input_ids'},indent=2,ensure_ascii=False))
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--task',choices=['subject','chapter','difficulty'],default='subject')
    parser.add_argument('--subject',default='')
    parser.add_argument('--label-mode',choices=['gold','provisional'],default='gold')
    parser.add_argument('--database',type=Path,default=REPORT/'annotation/reviews.sqlite3')
    parser.add_argument('--run-name',required=True)
    args = parser.parse_args()
    if not args.run_name or any(c not in 'abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789_-' for c in args.run_name):
        parser.error('Run name must contain only letters, digits, hyphens and underscores.')
    data = load_release()
    store = ReviewStore(args.database,data)
    result = run_experiment(data,store,TrainingConfig(args.task,args.subject,args.label_mode),REPORT/'experiments'/args.run_name)
    if result['status']=='blocked': raise SystemExit(2)


if __name__=='__main__':
    main()
