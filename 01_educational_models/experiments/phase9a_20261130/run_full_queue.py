from pathlib import Path
import subprocess,sys,json,time
E=Path(__file__).parent
started=time.time()
status=E/'full_run_status.json'
while True:
 p=E/'postdevelopment/live_translations.json'
 try:ready=len(json.loads(p.read_text('utf-8')))==3
 except (OSError,ValueError):ready=False
 status.write_text(json.dumps(dict(state='waiting_for_live_regression',started_unix=started,wait_seconds=time.time()-started)),encoding='utf-8')
 if ready:break
 if time.time()-started>1800:raise RuntimeError('Live regression did not finish; no competing Ollama benchmark was launched.')
 time.sleep(5)
status.write_text(json.dumps(dict(state='running',started_unix=time.time())),encoding='utf-8')
args=[sys.executable,'-B',str(E/'run_benchmark.py'),'--arm','full']
with (E/'full_benchmark.log').open('w',encoding='utf-8') as log:
 p=subprocess.run(args,cwd=E.parents[2],stdout=log,stderr=subprocess.STDOUT)
status.write_text(json.dumps(dict(state='complete' if p.returncode==0 else 'failed',exit_code=p.returncode,completed_unix=time.time(),elapsed_including_queue_seconds=time.time()-started)),encoding='utf-8')
print('Full benchmark process exit:',p.returncode,flush=True)
