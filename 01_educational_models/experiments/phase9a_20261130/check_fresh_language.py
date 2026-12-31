"""Run only after the frozen full benchmark; do not compete with its inference."""
from pathlib import Path
import json,time,sys
E=Path(__file__).parent
while True:
 try:
  status=json.loads((E/'full_run_status.json').read_text('utf-8'))
 except (OSError,ValueError):status={}
 if status.get('state')=='failed':raise RuntimeError('Benchmark failed; inspect its evidence before more inference.')
 if status.get('state')=='complete':break
 time.sleep(5)
sys.path.insert(0,str(E.parents[1]/'src'))
from multilingual.translation import translate_text
from multilingual.config import REVISION
from ollama_client import OllamaClient
class Capture(OllamaClient):
 def __init__(self):super().__init__();self.raw=None
 def generate(self,*args,**kwargs):
  try:self.raw=super().generate(*args,**kwargs);return self.raw
  except Exception as exc:
   self.raw=getattr(exc,'response',None);raise
rows=[]
for source,target in [('12 V और 4 ohm प्रतिरोध के लिए धारा निकालो।','en'),("The current is 3 A. Use Ohm's law: I=V/R=12/4=3 A.",'hi'),("The current is 3 A. Use Ohm's law: I=V/R=12/4=3 A.",'hi-Latn')]:
 c=Capture();r=dict(source=source,target=target,revision=REVISION);start=time.perf_counter()
 try:r['result']=translate_text(source,target,client=c)
 except Exception as exc:r['error']=type(exc).__name__+': '+str(exc)
 r.update(raw_response=c.raw,metadata=c.last_generation,seconds=time.perf_counter()-start)
 rows.append(r);(E/'fresh_language_v3.json').write_text(json.dumps(rows,ensure_ascii=False,indent=2),encoding='utf-8')
 print(json.dumps(r,ensure_ascii=False),flush=True)
