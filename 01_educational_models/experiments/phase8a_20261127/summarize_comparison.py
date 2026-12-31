"""Aggregate real evidence; software passes are never accuracy labels."""
from pathlib import Path
import json,hashlib,statistics,math
from collections import Counter
import score_pilot
s=Path(__file__).parent
result={'qualification':'Exposed development pilot. Result/term/fixture screens are not whole-answer accuracy, reasoning quality or educator gold.'}
arms={name:score_pilot.score_arm(name) for name in ['baseline','after']}
for name,data in arms.items():
    assert data['overall']['n']==30,(name,'Incomplete arm')
    times=[r['seconds'] for r in data['rows']]
    raw=[json.loads(p.read_text()) for p in (s/name).glob('*.json') if p.name!='metadata.json']
    calls=[c for r in raw for c in r['calls']]
    data['latency']={'mean_seconds':statistics.mean(times),'median_seconds':statistics.median(times),'p95_seconds':sorted(times)[math.ceil(.95*len(times))-1],'total_seconds':sum(times),'min_seconds':min(times),'max_seconds':max(times)}
    data['call_evidence']={'n':len(calls),'truncated_calls':sum(c.get('metadata',{}).get('done_reason')=='length' for c in calls),'call_errors':sum('error' in c for c in calls),'options':[json.loads(v) for v in sorted({json.dumps(c.get('metadata',{}).get('options',{}),sort_keys=True) for c in calls})],'output_tokens':sum(c.get('metadata',{}).get('eval_count') or 0 for c in calls),'prompt_tokens_evaluated':sum(c.get('metadata',{}).get('prompt_eval_count') or 0 for c in calls)}
    data['by_difficulty_hint']={level:dict(n=len(rows),screens_assessed=sum(r['reference'].get('checked',False) for r in rows),screens_matched=sum(r['reference'].get('matched') is True for r in rows)) for level in ['Easy','Moderate','Tough'] if (rows:=[r for r in data['rows'] if r['difficulty']==level])}
    result[name]=data
before={r['id']:r for r in arms['baseline']['rows']};after={r['id']:r for r in arms['after']['rows']}
paired=[k for k in before if before[k]['reference'].get('checked') and after[k]['reference'].get('checked')]
result['paired_screens']={'n':len(paired),'before_matched':sum(before[k]['reference']['matched'] for k in paired),'after_matched':sum(after[k]['reference']['matched'] for k in paired),'fixed':[k for k in paired if not before[k]['reference']['matched'] and after[k]['reference']['matched']],'regressed':[k for k in paired if before[k]['reference']['matched'] and not after[k]['reference']['matched']],'newly_assessable':[k for k in before if not before[k]['reference'].get('checked') and after[k]['reference'].get('checked')],'lost_assessment':[k for k in before if before[k]['reference'].get('checked') and not after[k]['reference'].get('checked')]}
meta={a:json.loads((s/a/'metadata.json').read_text()) for a in arms}
result['conditions']={'case_hash_equal':meta['baseline']['frozen_cases_sha256']==meta['after']['frozen_cases_sha256'],'model_equal':meta['baseline']['model']==meta['after']['model'],'options_equal':result['baseline']['call_evidence']['options']==result['after']['call_evidence']['options'],'source_snapshot_baseline':'baseline_src/','classifier_invoked':False,'prefer_local':False,'rag_enabled':False,'order':'all baseline cases, offline regressions, routing diagnostic, stopped 12-case after candidate, quantity-guard fix, full restarted after cases; serial local inference','timing_limitations':'Single sequential runs, no randomized repetitions; prior partial after prompts may warm the prefix cache for restarted questions. Cold/warm cache, load, minor concurrent audit activity and host variation prevent a causal speed claim.'}
c=json.loads((s/'classification_diagnostic.json').read_text());rows=c['rows'];usable=[r for r in rows if 'classification' in r]
result['classification_diagnostic']={'n':len(rows),'errors':sum('error' in r for r in rows),'subject_hint_agreement':sum(r['classification'].get('subject')==r['subject_hint'] for r in usable),'chapter_exact_hint_agreement':sum(r['classification'].get('chapter')==r['chapter_hint'] for r in usable),'difficulty_hint_agreement':sum(r['classification'].get('difficulty')==r['difficulty_hint'] for r in usable),'ollama_calls':sum(r['calls'] for r in rows),'mean_seconds':statistics.mean(r['seconds'] for r in rows),'qualification':'Provisional authored hints; exact chapter spelling is not a taxonomy-equivalence judgement. No policy selection or model changes.'}
result['scorer_sha256']=hashlib.sha256((s/'score_pilot.py').read_bytes()).hexdigest()
(s/'comparison_summary.json').write_text(json.dumps(result,indent=2));print(json.dumps({k:v for k,v in result.items() if k not in arms},indent=2))
