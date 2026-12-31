from pathlib import Path
import sys,json,shutil,hashlib,subprocess,os
R=Path(__file__).parent;C=R/'candidate';B=R/'baseline';D=Path(r'C:\Users\vansh\Documents\Codex\robovaani-model-research')
if len(sys.argv)==1:
 assert not B.exists();shutil.copytree(C,B,ignore=shutil.ignore_patterns('__pycache__'))
 for p in (R/'before').rglob('*'):
  if p.is_file():shutil.copyfile(p,B/p.relative_to(R/'before'))
 env=dict(os.environ,PYTHONDONTWRITEBYTECODE='1',PYTHONUTF8='1')
 subprocess.run([sys.executable,'-B',str(Path(__file__)),'probe'],env=env,check=True)
else:
 sys.path.insert(0,str(B/'01_educational_models/src'))
 from visual_learning import build_visual
 from visual_learning.rendering import render_visual
 from visual_learning.specs import KINDS
 q='Draw a ray diagram of image formation through a convex lens with the object beyond 2F.';v=build_visual(q)
 brain=build_visual('Draw the human brain.');rendered=render_visual(brain.spec)
 (R/'inspection/brain_before.png').write_bytes(rendered.png)
 (R/'before_results.json').write_text(json.dumps(dict(question=q,status=v.status,reason=v.reason,spec_present=v.spec is not None,brain_facts=rendered.facts,original_visual_kinds=sorted(KINDS)),indent=2),encoding='utf-8')
 print('Before: ray optics',v.status,v.reason,'brain',rendered.facts)
