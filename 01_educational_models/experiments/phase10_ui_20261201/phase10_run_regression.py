from pathlib import Path
import subprocess,json,time,os
D=Path(r'C:\Users\vansh\Documents\Codex\robovaani-model-research')
E=D/'01_educational_models/experiments/phase10_ui_20261201'
old=json.loads((D/'01_educational_models/experiments/phase9a_20261130/regression_run.json').read_text('utf-8'))
cmd=old['command'][:]
cmd=[str(E/'broad_test_tmp') if c.startswith('--basetemp=') else c for c in cmd]
# Preserve the original argument form when redirecting evidence paths.
cmd=[('--basetemp='+str(E/'broad_test_tmp')) if c==str(E/'broad_test_tmp') else ('--junitxml='+str(E/'broad_regression.xml')) if c.startswith('--junitxml=') else c for c in cmd]
insert=next(i for i,c in enumerate(cmd) if c.startswith('--junitxml='))
cmd.insert(insert,str(D/'tests/test_phase10_ui.py'))
env=dict(os.environ,PYTHONDONTWRITEBYTECODE='1',PYTHONUTF8='1',HF_HUB_OFFLINE='1')
t=time.perf_counter()
result=subprocess.run(cmd,cwd=D,env=env,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,text=True,encoding='utf-8',errors='replace')
(E/'broad_regression.log').write_text(result.stdout,encoding='utf-8')
(E/'broad_regression_run.json').write_text(json.dumps({'command':cmd,'exit_code':result.returncode,'seconds':time.perf_counter()-t},indent=2),encoding='utf-8')
print(result.stdout[-9000:]);raise SystemExit(result.returncode)
