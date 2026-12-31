"""Real local Qwen and student AppTest evidence, never a microphone test."""
from pathlib import Path
import sys,os,json,time,copy
R=Path(__file__).parent;D=Path(r'C:\Users\vansh\Documents\Codex\robovaani-model-research')
sys.path.insert(0,str(D/'01_educational_models/src'));os.environ['PYTHONDONTWRITEBYTECODE']='1'
from ollama_client import OllamaClient
from answer_generator import generate_answer_result
CASES={
 'lens':('Physics','Draw a ray diagram of image formation through a convex lens with the object beyond 2F.'),
 'mirror':('Physics','Draw a ray diagram for a convex mirror with object beyond 2F.'),
 'brain':('Biology','Show the human brain and highlight the thalamus.'),
}
mode,key=sys.argv[1:];subject,q=CASES[key];start=time.perf_counter();calls=[]
original=OllamaClient.generate
def recorded(self,*a,**kw):
 t=time.perf_counter();event=dict(answer=kw.get('answer',False));calls.append(event)
 try:r=original(self,*a,**kw);event['response']=r;return r
 except Exception as exc:event['error']=str(exc);raise
 finally:event.update(seconds=time.perf_counter()-t,metadata=self.last_generation)
OllamaClient.generate=recorded
row=dict(mode=mode,key=key,question=q,requested_subject_hint=subject,qualification='Development smoke; no educator accuracy metric and no microphone recording.')
try:
 if mode=='qwen':
  row['answer']=generate_answer_result(q,subject,client=OllamaClient(),prefer_local=False)
  row['mode_details']='Direct real Qwen answer with normal bounded deterministic repair; subject is supplied, not measured classification.'
 elif mode=='app':
  from streamlit.testing.v1 import AppTest
  app=AppTest.from_file(str(D/'01_educational_models/src/unified_classifier_app.py')).run(timeout=420)
  app.text_area(key='question_input').set_value(q);app.button(key='submit_question').click().run(timeout=420)
  row['result']=copy.deepcopy(app.session_state['workflow_result']);row['exceptions']=[str(e.value) for e in app.exception];row['errors']=[str(e.value) for e in app.error]
  first_calls=len(calls);answer=copy.deepcopy(app.session_state['workflow_result'].get('answer'))
  from visual_learning import build_visual
  from visual_learning.visual_elements import build_context
  c=build_context(build_visual(q).spec);name='Image' if key=='lens' else 'Thalamus'
  target=next(e.id for e in c.elements if e.name==name)
  selector=next(x for x in app.multiselect if x.label.startswith('Highlight visual'))
  selector.set_value([target]).run(timeout=90)
  row['highlight_extra_ollama_calls']=len(calls)-first_calls
  row['highlight_answer_unchanged']=app.session_state['workflow_result'].get('answer')==answer
  row['image_count']=len(app.image);row['download_count']=len(app.get('download_button'));row['highlight_exceptions']=[str(e.value) for e in app.exception]
  selector=next(x for x in app.multiselect if x.label.startswith('Highlight visual'));selector.set_value([]).run(timeout=90)
  row['clear_extra_ollama_calls']=len(calls)-first_calls;row['clear_answer_unchanged']=app.session_state['workflow_result'].get('answer')==answer
  row['mode_details']='Real student Streamlit AppTest with active classifier checkpoints and local Qwen review; headless, not a browser/microphone test.'
 else:raise ValueError(mode)
except Exception as exc:row['error']=type(exc).__name__+': '+str(exc)
row.update(seconds=time.perf_counter()-start,calls=calls)
(R/('live_'+mode+'_'+key+'.json')).write_text(json.dumps(row,indent=2,default=str),encoding='utf-8')
print(json.dumps({k:v for k,v in row.items() if k not in ('calls','answer','result')},default=str))
