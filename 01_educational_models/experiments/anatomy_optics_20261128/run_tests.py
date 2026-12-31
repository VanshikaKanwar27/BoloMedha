from pathlib import Path
import subprocess,sys,time,json,os
R=Path(__file__).parent;D=Path(r'C:\Users\vansh\Documents\Codex\robovaani-model-research');arm=sys.argv[1]
args=[sys.executable,'-B','-m','pytest','-q','-p','no:cacheprovider','-m','not integration','--junitxml='+str(R/(arm+'.xml')),'--basetemp='+str(R/(arm+'_temp')),'--durations=8']
if arm=='focused':args+=['tests/test_anatomy_ray_optics.py','tests/test_universal_visual_commands.py','tests/test_detailed_anatomy.py']
elif arm=='all':args+=['tests']
else:raise ValueError(arm)
env=dict(os.environ,PYTHONDONTWRITEBYTECODE='1',PYTHONUTF8='1');start=time.perf_counter()
with (R/(arm+'.log')).open('w',encoding='utf-8') as out:r=subprocess.run(args,cwd=D,env=env,stdout=out,stderr=subprocess.STDOUT)
result=dict(command=args,exit_code=r.returncode,seconds=time.perf_counter()-start)
(R/(arm+'_run.json')).write_text(json.dumps(result,indent=2),encoding='utf-8');print(json.dumps(result));print((R/(arm+'.log')).read_text('utf-8')[-6500:])
