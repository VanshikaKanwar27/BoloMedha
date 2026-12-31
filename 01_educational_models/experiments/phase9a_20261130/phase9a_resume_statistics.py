"""Read-only analysis of all saved observations; never calls models."""
from pathlib import Path
from collections import Counter
import hashlib,json,statistics
D=Path(r'C:\Users\vansh\Documents\Codex\robovaani-model-research')
E=D/'01_educational_models/experiments/phase9a_20261130'
rows=[json.loads(x) for x in (E/'full_responses.jsonl').read_text('utf-8').splitlines() if x.strip()]
source=json.loads((E/'benchmark_150.json').read_text('utf-8'))
references={r['id']:r for r in source}
scored={r['id']:r for r in json.loads((E/'scored_observations.json').read_text('utf-8'))}
manifest=json.loads((E/'benchmark_manifest.json').read_text('utf-8'))
assert len(rows)==len({r['id'] for r in rows})==150
assert {r['id'] for r in rows}=={r['id'] for r in source}
assert hashlib.sha256((E/'benchmark_150.json').read_bytes()).hexdigest()==manifest['sha256']
labels=['Mathematics','Physics','Chemistry','Biology','Computer Science']

def summarize(group):
    n=len(group)
    routed=lambda r:r.get('active_routing',{}).get('subject','Unresolved')
    matrix=[[sum(r['expected_subject']==a and routed(r)==b for r in group) for b in labels] for a in labels]
    subject={}
    for s in labels:
        tp=sum(r['expected_subject']==s and routed(r)==s for r in group)
        support=sum(r['expected_subject']==s for r in group)
        predicted=sum(routed(r)==s for r in group)
        p=tp/predicted if predicted else 0
        recall=tp/support if support else 0
        subject[s]={'precision':p,'recall':recall,'f1':2*p*recall/(p+recall) if p+recall else 0,'support':support,'matches':tp}
    mapped=[r for r in group if r['expected_chapter'] is not None]
    condition=[r for r in mapped if routed(r)==r['expected_subject']]
    completed=[r for r in group if r.get('response')]
    errors=[r for r in group if r.get('error')]
    numeric=[scored[r['id']]['numeric_rescore'] for r in completed if scored[r['id']].get('numeric_rescore',{}).get('checked')]
    return dict(n=n,subject_matches=sum(routed(r)==r['expected_subject'] for r in group),
        subject_agreement=sum(routed(r)==r['expected_subject'] for r in group)/n,
        raw_subject_matches=sum(r.get('raw_subject')==r['expected_subject'] for r in group),
        macro_precision=statistics.mean(s['precision'] for s in subject.values()),
        macro_recall=statistics.mean(s['recall'] for s in subject.values()),
        macro_f1=statistics.mean(s['f1'] for s in subject.values()),
        subject_confusion=matrix,subject_class_metrics=subject,
        chapter_mapped=len(mapped),chapter_matches=sum(r.get('active_routing',{}).get('chapter')==r['expected_chapter'] for r in mapped),
        chapter_conditional_n=len(condition),chapter_conditional_matches=sum(r.get('active_routing',{}).get('chapter')==r['expected_chapter'] for r in condition),
        complete=len(completed),failed=len(errors),
        truncated=sum(r.get('generation',{}).get('done_reason')=='length' or r.get('error','').startswith('OllamaTruncatedError:') for r in group),
        error_types=dict(Counter(r['error'].split(':')[0] for r in errors)),
        numeric_checked=len(numeric),numeric_matches=sum(x['match'] for x in numeric),
        language_hint_matches=sum(scored[r['id']].get('language_hint')==r['language'] for r in completed),
        difficulty_matches_case_insensitive=sum(str(r.get('active_routing',{}).get('difficulty','')).casefold()==str(references[r['id']]['difficulty']).casefold() for r in group),
        mean_seconds=statistics.mean(r['seconds'] for r in group),median_seconds=statistics.median(r['seconds'] for r in group))

out={'qualification':'Provisional author labels; zero educator-approved references; software/narrow numeric checks are not overall answer accuracy.',
    'raw_records_sha256':hashlib.sha256((E/'full_responses.jsonl').read_bytes()).hexdigest(),
    'overall':summarize(rows),
    'per_language':{l:summarize([r for r in rows if r['language']==l]) for l in ('en','hi','hi-Latn')},
    'per_subject':{s:summarize([r for r in rows if r['expected_subject']==s]) for s in labels},
    'per_subject_language':{s:{l:summarize([r for r in rows if r['expected_subject']==s and r['language']==l]) for l in ('en','hi','hi-Latn')} for s in labels},
    'latency_outlier':max(({'id':r['id'],'seconds':r['seconds'],'hours':r['seconds']/3600,'answer_seconds':r.get('answer_seconds'),'routing_seconds':r.get('routing_seconds'),'routing_timings_ms':r.get('active_routing',{}).get('timings')} for r in rows),key=lambda r:r['seconds']),
    'difficulty_reference_fields':sorted(set(k for r in source for k in r if 'difficult' in k)),
    'source_fields':sorted(source[0]),
    'frozen_files_unchanged':{}}
checkpoint=json.loads((E/'resume_checkpoint_hashes.json').read_text('utf-8'))
for name in ('full_responses.jsonl','benchmark_150.json','benchmark_manifest.json','pilot_responses.jsonl','full_metrics.json'):
    rel=str((E/name).relative_to(D))
    unchanged=hashlib.sha256((E/name).read_bytes()).hexdigest()==checkpoint[rel]
    assert unchanged,name
    out['frozen_files_unchanged'][name]=unchanged
(E/'resume_final_statistics.json').write_text(json.dumps(out,ensure_ascii=False,indent=2),encoding='utf-8')
print(json.dumps({k:out[k] for k in ('overall','latency_outlier','difficulty_reference_fields','source_fields','frozen_files_unchanged')},ensure_ascii=False,indent=2))
