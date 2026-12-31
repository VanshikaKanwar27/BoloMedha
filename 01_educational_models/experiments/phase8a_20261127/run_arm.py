"""Real Ollama responses through the frozen baseline or current answer pipeline."""
import sys,os,json,time,hashlib,traceback
from pathlib import Path
stage=Path(__file__).parent;work=Path(r'C:\Users\vansh\Documents\Codex\robovaani-model-research');arm=sys.argv[1]
source=stage/'baseline_src' if arm=='baseline' else work/'01_educational_models/src'
sys.path.insert(0,str(source));os.environ['ROBOVAANI_MODELS_DIR']=str(work/'01_educational_models/models')
os.environ['PYTHONDONTWRITEBYTECODE']='1'
from answer_generator import generate_answer_result
from ollama_client import OllamaClient
from local_config import get_settings
import requests
output=stage/arm;output.mkdir(exist_ok=True)
cases=json.loads((stage/'frozen_cases.json').read_text());started=time.time()
class Recorder(OllamaClient):
    def __init__(self):super().__init__();self.calls=[]
    def generate(self,prompt,**kwargs):
        event={'prompt':prompt,'kwargs':kwargs,'started_unix':time.time()};t=time.perf_counter();self.calls.append(event)
        try:raw=super().generate(prompt,**kwargs);event['raw_response']=raw;return raw
        except Exception as exc:event['error']=type(exc).__name__+': '+str(exc);raise
        finally:event['seconds']=time.perf_counter()-t;event['metadata']=self.last_generation
client=Recorder();settings=client.settings
with requests.Session() as session:
    session.trust_env=False
    response=session.post(settings.ollama_url+'/api/show',json={'model':settings.ollama_model},timeout=(3,10));response.raise_for_status();show=response.json()
meta=dict(arm=arm,source=str(source),frozen_cases_sha256=hashlib.sha256((stage/'frozen_cases.json').read_bytes()).hexdigest(),model=settings.ollama_model,model_details=show.get('details'),model_parameters=show.get('parameters'),source_sha256={p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in source.glob('*.py')},prefer_local=False,rag_enabled=False,classifier_invoked=False,qualification='Fixed subject/chapter/difficulty hints isolate answer generation. Exposed development diagnostics; no educator gold or general-accuracy claim.',started_unix=started)
(output/'metadata.json').write_text(json.dumps(meta,indent=2))
for case in cases:
    path=output/(case['id']+'.json')
    if path.exists():continue
    if time.time()-started>5400:raise SystemExit('Arm exceeded 90-minute bound; completed rows preserved.')
    t=time.perf_counter();before=len(client.calls);row=dict(case=case)
    try:row['answer']=generate_answer_result(case['question'],case['subject'],case['chapter'],case['difficulty'],client=client,prefer_local=False)
    except Exception as exc:row.update(error=type(exc).__name__+': '+str(exc),traceback=traceback.format_exc())
    row.update(seconds=time.perf_counter()-t,calls=client.calls[before:]);path.write_text(json.dumps(row,indent=2,ensure_ascii=False,default=str),encoding='utf-8')
    print(json.dumps(dict(id=case['id'],arm=arm,seconds=round(row['seconds'],2),calls=len(row['calls']),status=row.get('answer',{}).get('status'),error=row.get('error')),ensure_ascii=False),flush=True)
meta.update(completed=len(list(output.glob('*.json')))-1==len(cases),elapsed_seconds=time.time()-started)
(output/'metadata.json').write_text(json.dumps(meta,indent=2));print('ARM FINISHED',arm,flush=True)
