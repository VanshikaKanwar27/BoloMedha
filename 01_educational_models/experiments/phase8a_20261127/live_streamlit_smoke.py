"""Actual student application via Streamlit AppTest and real local Ollama.

This is a headless application check, not a browser/microphone test.
"""
from pathlib import Path
import sys,os,json,time,copy
stage=Path(__file__).parent;work=Path(r'C:\Users\vansh\Documents\Codex\robovaani-model-research')
sys.path.insert(0,str(work/'01_educational_models/src'));os.environ['PYTHONDONTWRITEBYTECODE']='1'
from streamlit.testing.v1 import AppTest
from ollama_client import OllamaClient
original=OllamaClient.generate;calls=[]
def recorded(self,*args,**kwargs):
    t=time.perf_counter();event={'kwargs':kwargs,'started_unix':time.time()};calls.append(event)
    try:r=original(self,*args,**kwargs);event['raw_response']=r;return r
    except Exception as exc:event['error']=str(exc);raise
    finally:event.update(seconds=time.perf_counter()-t,metadata=self.last_generation)
OllamaClient.generate=recorded
ids={'M03','P06','C03','B02','S04'};rows=[]
for c in json.loads((stage/'frozen_cases.json').read_text()):
    if c['id'] not in ids:continue
    t=time.perf_counter();before=len(calls)
    r={'id':c['id'],'subject_hint':c['subject'],'question':c['question'],'test_mode':'real Streamlit AppTest + real Ollama; no browser/microphone'}
    try:
        app=AppTest.from_file(str(work/'01_educational_models/src/unified_classifier_app.py')).run(timeout=420)
        app.text_area(key='question_input').set_value(c['question'])
        app.button(key='submit_question').click().run(timeout=420)
        result=copy.deepcopy(app.session_state['workflow_result'])
        r.update(result=result,exceptions=[str(e.value) for e in app.exception],errors=[str(e.value) for e in app.error])
        initial=len(calls);app.run(timeout=90)
        r['rerun_extra_ollama_calls']=len(calls)-initial
        r['rerun_answer_unchanged']=app.session_state['workflow_result']==result
        r['software_pass']=bool(result.get('answer')) and not result.get('error') and not r['exceptions'] and not r['errors'] and not r['rerun_extra_ollama_calls'] and r['rerun_answer_unchanged']
    except Exception as exc:r.update(error=type(exc).__name__+': '+str(exc),software_pass=False)
    r.update(seconds=time.perf_counter()-t,calls=calls[before:]);rows.append(r)
    (stage/'live_streamlit_smoke.json').write_text(json.dumps({'rows':rows,'qualification':'Software/runtime evidence only; narrow answer screens separately reported. No new microphone verification.'},indent=2,default=str),encoding='utf-8')
    print(json.dumps({k:r.get(k) for k in ['id','seconds','software_pass','exceptions','errors','error','rerun_extra_ollama_calls','rerun_answer_unchanged']}),flush=True)
assert len(rows)==5 and all(r['software_pass'] for r in rows),'See saved actual app failures'
