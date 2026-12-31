"""Analyze frozen observations; source-label agreement is not verified accuracy."""
from pathlib import Path
from collections import Counter
import json,statistics,re,math,sys,hashlib
E=Path(__file__).parent;S=E.parents[1]/'src';sys.path.insert(0,str(S))
from sklearn.metrics import accuracy_score,precision_recall_fscore_support,confusion_matrix
from multilingual.text import detect_language
from classification import SUBJECTS,MODEL_FILES
from chapter_taxonomy import CHAPTERS
import joblib
from routing_policy import curriculum_labels
source=json.loads((E/'benchmark_150.json').read_text('utf-8'))
rows=list(map(json.loads,(E/'full_responses.jsonl').read_text('utf-8').splitlines()))
assert len(rows)==150 and len({r['id'] for r in rows})==150,'Full benchmark must finish before final analysis.'
assert {r['id'] for r in rows}=={r['id'] for r in source}
labels=tuple(SUBJECTS);metrics={}
candidate_labels={s:list(joblib.load(E.parents[1]/'models'/MODEL_FILES[s.lower()]).classes_) if s in ('Mathematics','Physics') else list(curriculum_labels(s,tuple(CHAPTERS[s]))) if s=='Biology' else list(CHAPTERS[s]) for s in labels}
def number(text):
 if '/' in text:
  a,b=text.split('/');return float(a)/float(b)
 return float(text)
for row in rows:
 row['evaluation_flags']=[]
 response=row.get('response')
 if response:
  final=response['final_answer'];expected=row['reference']
  # Rescore conservatively; the original diagnostic screen remains untouched.
  nums=re.findall(r'(?<![\w.])[+-]?\d+(?:\.\d+)?(?:/\d+)?',final)
  assessable=bool(re.fullmatch(r'[+-]?\d+(?:\.\d+)?(?:/\d+)?',expected) and len(nums)==1 and not re.search(r'%|percent|प्रतिशत|फीसदी',final,re.I))
  row['numeric_rescore']=dict(checked=assessable,match=math.isclose(number(nums[0]),number(expected),rel_tol=1e-6,abs_tol=1e-6) if assessable else None,
    scope='One isolated final numeric token. Percentages, multiple results, unit correctness and reasoning are unassessed.')
  prose='\n'.join([response['concept'],*response['steps'],final])
  row['language_hint']=detect_language(prose).language
  if row['language']=='hi-Latn' and row['language_hint']!='hi-Latn':row['evaluation_flags'].append('No recognized Roman-Hindi lexical markers; script-only match was insufficient.')
  if row['language']=='hi' and row['language_hint']!='hi':row['evaluation_flags'].append('Expected Hindi script is missing.')
  if row.get('arithmetic_check',{}).get('incorrect'):row['evaluation_flags'].append('A supported explicit equality failed the existing arithmetic checker.')

for lang in ('en','hi','hi-Latn'):
 subset=[r for r in rows if r['language']==lang];truth=[r['expected_subject'] for r in subset]
 routed=[r.get('active_routing',{}).get('subject','Unresolved') for r in subset]
 raw=[r.get('raw_subject','Unresolved') for r in subset]
 p,rec,f1,support=precision_recall_fscore_support(truth,routed,labels=labels,zero_division=0)
 mapped=[r for r in subset if r['expected_chapter'] is not None]
 represented=[r for r in mapped if r['expected_chapter'] in candidate_labels[r['expected_subject']]]
 condition=[r for r in mapped if r.get('active_routing',{}).get('subject')==r['expected_subject']]
 chapter_match=lambda r:r.get('active_routing',{}).get('chapter')==r['expected_chapter']
 valid=[r for r in subset if r.get('response')]
 numeric=[r for r in valid if r['numeric_rescore']['checked']]
 chapter_errors=[r for r in mapped if not chapter_match(r)]
 metrics[lang]=dict(n=len(subset),raw_subject_agreement=accuracy_score(truth,raw),active_subject_agreement=accuracy_score(truth,routed),
  active_subject_macro_precision=float(p.mean()),active_subject_macro_recall=float(rec.mean()),active_subject_macro_f1=float(f1.mean()),
  subject_confusion_matrix=confusion_matrix(truth,routed,labels=labels).tolist(),
  per_subject={s:dict(precision=float(p[i]),recall=float(rec[i]),f1=float(f1[i]),support=int(support[i])) for i,s in enumerate(labels)},
  chapters=dict(mapped=len(mapped),exact_matches=sum(chapter_match(r) for r in mapped),represented=len(represented),represented_matches=sum(chapter_match(r) for r in represented),
   correct_subject_n=len(condition),correct_subject_chapter_matches=sum(chapter_match(r) for r in condition),
   chapter_errors=len(chapter_errors),chapter_errors_with_subject_error=sum(r.get('active_routing',{}).get('subject')!=r['expected_subject'] for r in chapter_errors)),
  completed_answers=len(valid),errors=Counter(r.get('error','').split(':')[0] for r in subset if r.get('error')),
  qwen_subject_matches_complete=sum(r['response'].get('subject')==r['expected_subject'] for r in valid),
  numeric_screen=dict(checked=len(numeric),matches=sum(r['numeric_rescore']['match'] for r in numeric)),
  expected_language_hint_matches=sum(r.get('language_hint')==lang for r in valid),
  total_mean_seconds=statistics.mean(r['seconds'] for r in subset),total_median_seconds=statistics.median(r['seconds'] for r in subset),
  answer_mean_seconds=statistics.mean(r['answer_seconds'] for r in subset if 'answer_seconds' in r),
  per_subject_chapter={s:dict(n=sum(r['expected_subject']==s for r in mapped),exact_matches=sum(r['expected_subject']==s and chapter_match(r) for r in mapped)) for s in labels})
out=dict(qualification='Original author-labelled development probes; AI-authored translations are not educator-approved. Fifty correlated families, not 150 independent gold questions. Agreement, script hints and numeric screens are not general educational accuracy.',
 n=150,families=50,labels=labels,per_language=metrics,
 latency_outliers=[dict(id=r['id'],seconds=r['seconds'],answer_seconds=r.get('answer_seconds'),generation=r.get('generation')) for r in sorted(rows,key=lambda r:r['seconds'],reverse=True)[:5]],
 raw_generation_options={json.dumps(r['generation']['options'],sort_keys=True) for r in rows if r.get('generation')},
 educator_reviewed=0,terminology_and_reasoning_review='Qualified bilingual educational evaluation remains required.')
out['raw_generation_options']=list(out['raw_generation_options'])
(E/'full_metrics.json').write_text(json.dumps(out,indent=2,ensure_ascii=False),encoding='utf-8')
(E/'scored_observations.json').write_text(json.dumps(rows,indent=2,ensure_ascii=False),encoding='utf-8')

import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
fig,axes=plt.subplots(1,3,figsize=(17,5.6),layout='constrained')
short=['Math','Physics','Chemistry','Biology','CS']
for ax,(lang,m) in zip(axes,metrics.items()):
 matrix=m['subject_confusion_matrix'];ax.imshow(matrix,cmap='Blues',vmin=0,vmax=10)
 ax.set(xticks=range(5),yticks=range(5),xticklabels=short,yticklabels=short,xlabel='Active routed subject',ylabel='Author reference subject',title=lang+' (n=50)')
 ax.tick_params(axis='x',rotation=40)
 for i in range(5):
  for j in range(5):ax.text(j,i,str(matrix[i][j]),ha='center',va='center',color='white' if matrix[i][j]>5 else 'black')
fig.suptitle('Provisional author-label agreement — no educator gold',fontsize=15)
fig.savefig(E/'subject_confusions.png',dpi=160);fig.savefig(E/'subject_confusions.svg');plt.close(fig)
print(json.dumps(out,indent=2,ensure_ascii=False)[:6500])
