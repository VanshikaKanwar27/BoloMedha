import sys,json,time
from pathlib import Path
stage=Path(__file__).parent;work=Path(r'C:\Users\vansh\Documents\Codex\robovaani-model-research');sys.path.insert(0,str(work/'01_educational_models/src'))
from classification import Classifier,load_models
from ollama_client import OllamaClient
class Recorder(OllamaClient):
    def __init__(self):super().__init__();self.calls=0
    def generate(self,*args,**kwargs):self.calls+=1;return super().generate(*args,**kwargs)
client=Recorder();engine=Classifier(load_models(),client=client);rows=[]
ids={'M01','M03','M06','P01','P04','P05','C01','C05','C06','B02','B04','B06','S01','S02','S05'}
for case in json.loads((stage/'frozen_cases.json').read_text()):
    if case['id'] not in ids:continue
    t=time.perf_counter();before=client.calls;r={'id':case['id'],'subject_hint':case['subject'],'chapter_hint':case['chapter'],'difficulty_hint':case['difficulty']}
    try:r['classification']=engine.classify(case['question'])
    except Exception as exc:r['error']=str(exc)
    r.update(seconds=time.perf_counter()-t,calls=client.calls-before);rows.append(r)
    (stage/'classification_diagnostic.json').write_text(json.dumps({'rows':rows,'qualification':'Agreement with provisional authored hints, not verified accuracy. No routing changes or tuning.'},indent=2,default=str));print(json.dumps({'id':case['id'],'classification':r.get('classification'),'error':r.get('error')},default=str),flush=True)
