from pathlib import Path
import os,sys,json,time,copy,hashlib
D=Path(r'C:\Users\vansh\Documents\Codex\robovaani-model-research')
E=D/'01_educational_models/experiments/phase9a_20261130/postdevelopment'
E.mkdir(exist_ok=True)
sys.path.insert(0,str(D/'01_educational_models/src'))
os.environ.update(PYTHONDONTWRITEBYTECODE='1',HF_HUB_OFFLINE='1')
from streamlit.testing.v1 import AppTest
from ollama_client import OllamaClient
from visual_learning import build_visual
from visual_learning.visual_elements import build_context
from visual_learning.interaction_rendering import render_interactive
from visual_learning.visual_speech import readiness
from local_config import get_settings

cases=[('Mathematics','Plot y = x² − 4 and explain its vertex and roots.'),
 ('Physics','Draw a convex lens ray diagram with the object beyond 2F.'),
 ('Chemistry','Show the molecular structure of ethanol.'),
 ('Biology','Show a detailed anatomical diagram of the human brain.'),
 ('Computer Science','Visualize bubble sort for [5, 3, 8, 1, 2].')]
original=OllamaClient.generate;calls=[]
def measured(self,*args,**kwargs):
 t=time.perf_counter();row=dict(answer=kwargs.get('answer',False));calls.append(row)
 try:
  response=original(self,*args,**kwargs);row['response']=response;return response
 except Exception as exc:row['error']=str(exc);raise
 finally:row.update(seconds=time.perf_counter()-t,metadata=self.last_generation)
OllamaClient.generate=measured
before={p.relative_to(D).as_posix():hashlib.sha256(p.read_bytes()).hexdigest() for p in (D/'01_educational_models/src').rglob('*.py')}
(E/'source_before.json').write_text(json.dumps(before,indent=2),encoding='utf-8')
rows=[]
for index,(subject,q) in enumerate(cases):
 start=time.perf_counter();begin=len(calls);row=dict(subject_expected=subject,question=q,mode='Unmocked Streamlit AppTest, real classifiers and local Ollama; no real microphone')
 try:
  app=AppTest.from_file(str(D/'01_educational_models/src/unified_classifier_app.py')).run(timeout=420)
  app.text_area(key='question_input').input(q).run(timeout=90)
  app.button(key='submit_question').click().run(timeout=420)
  result=copy.deepcopy(app.session_state['workflow_result'])
  row.update(result=result,exceptions=[str(x.value) for x in app.exception],ui_errors=[str(x.value) for x in app.error],branding=[x.value for x in app.title])
  v=build_visual(q);row['visual']=dict(status=v.status,reason=v.reason)
  if v.spec:
   row['visual']['spec']=json.loads(v.spec.to_json());ctx=build_context(v.spec);elements=list(ctx.elements)
   desired={'Mathematics':'Vertex','Physics':'Image','Chemistry':'Hydroxyl group','Biology':'Cerebrum','Computer Science':'Smallest element'}[subject]
   e=next((e for e in elements if desired.lower() in e.name.lower()),None)
   if e is None:e=next(iter(elements),None)
   if e:
    n=len(calls)
    field=next(x for x in app.text_input if x.label=='Typed visual command')
    field.input({'Mathematics':'शीर्ष को हाइलाइट करो।','Physics':'प्रतिबिंब को हाइलाइट करो।','Chemistry':'Ethanol ko highlight karo.','Biology':'प्रमस्तिष्क को हाइलाइट करो।','Computer Science':'सबसे छोटा तत्व को हाइलाइट करो।'}[subject]).run(timeout=90)
    next(x for x in app.button if x.label=='Apply visual command').click().run(timeout=90)
    row['interaction']=dict(element=e.name,selected=next(x for x in app.multiselect if x.label.startswith('Highlight visual')).value,answer_preserved=app.session_state['workflow_result']==result)
    zoom=next(x for x in app.slider if x.label=='Diagram zoom (%)');zoom.set_value(175).run(timeout=90)
    row['interaction']['zoom']=next(x for x in app.slider if x.label=='Diagram zoom (%)').value
    selected=tuple(next(x for x in app.multiselect if x.label.startswith('Highlight visual')).value)
    im=render_interactive(v.spec,0,selected)
    (E/f'preflight_{index}.png').write_bytes(im.png);(E/f'preflight_{index}.svg').write_bytes(im.svg)
    row['interaction']['exports']=dict(png_signature=im.png.startswith(b'\x89PNG'),svg_tag=b'<svg' in im.svg,download_controls=len(app.get('download_button')))
    next(x for x in app.button if x.label=='Clear highlights').click().run(timeout=90)
    row['interaction'].update(clear_selected=next(x for x in app.multiselect if x.label.startswith('Highlight visual')).value,answer_preserved_after_clear=app.session_state['workflow_result']==result,extra_ollama_calls=len(calls)-n)
  row['speech_readiness']=readiness()
 except Exception as exc:row['error']=type(exc).__name__+': '+str(exc)
 row.update(seconds=time.perf_counter()-start,calls=calls[begin:]);rows.append(row)
 (E/'predevelopment.json').write_text(json.dumps(rows,indent=2,ensure_ascii=False,default=str),encoding='utf-8')
 print(json.dumps(dict(subject=subject,seconds=row['seconds'],error=row.get('error'),classification=(row.get('result',{}).get('classification') or {}).get('subject'),visual=row.get('visual',{}).get('status')),ensure_ascii=False),flush=True)
