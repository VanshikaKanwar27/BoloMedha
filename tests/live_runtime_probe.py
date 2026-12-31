"""Bounded local execution/resource measurements; write only to a temp path."""
import argparse,json,os,sys,time,threading,subprocess,socket
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
from unittest.mock import patch

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'01_educational_models/src'))
QUESTIONS=[
 ('math','Plot y=x^2-6*x+8 with roots, vertex and tangent at x=4.'),
 ('physics','Draw three resistors of 4 ohm, 6 ohm and 2 ohm in series across 24 V.'),
 ('chemistry','Show a reaction-energy diagram with reactants=-15 kJ/mol, products=25 kJ/mol, transition state=85 kJ/mol.'),
 ('biology','Show the Bb × bb Punnett square and genotype and phenotype ratios.'),
 ('computing','Visualize selection sort on [7,-2,5,0] after every pass.')]


def main():
    parser=argparse.ArgumentParser();parser.add_argument('--output',type=Path,required=True);parser.add_argument('--memory-recheck',action='store_true');args=parser.parse_args()
    if args.output.exists(): raise RuntimeError('Do not overwrite measurements')
    import psutil,requests
    started=time.perf_counter();stop=threading.Event();samples=[]
    def monitor():
        previous={};previous_time=time.perf_counter()
        while not stop.wait(.2):
            processes=[psutil.Process()]+psutil.Process().children(recursive=True)
            processes += [p for p in psutil.process_iter(['name']) if any(name in (p.info['name'] or '').lower() for name in ('ollama','llama-server'))]
            row=dict(seconds=time.perf_counter()-started,python_rss=0,ollama_rss=0,system_available=psutil.virtual_memory().available)
            cpu={}
            for process in {p.pid:p for p in processes}.values():
                try:
                    key='ollama' if any(name in process.name().lower() for name in ('ollama','llama-server')) else 'python'
                    row[key+'_rss']+=process.memory_info().rss
                    t=process.cpu_times();cpu[process.pid]=t.user+t.system
                except (psutil.NoSuchProcess,psutil.AccessDenied): pass
            now=time.perf_counter();row['machine_cpu_percent']=100*sum(max(0,v-previous.get(pid,v)) for pid,v in cpu.items())/max(.001,now-previous_time)/psutil.cpu_count()
            previous=cpu;previous_time=now;samples.append(row)
    thread=threading.Thread(target=monitor,daemon=True);thread.start()
    output=dict(python=sys.version,cpu_count=psutil.cpu_count(),system_ram=psutil.virtual_memory().total,rows=[],concurrency=[],servers=[],samples=samples)
    def save(): args.output.write_text(json.dumps(output,indent=2,ensure_ascii=False,default=str),encoding='utf-8')
    def size(folder): return sum(p.stat().st_size for p in folder.rglob('*') if p.is_file()) if folder.exists() else None
    output['model_directory_bytes']=size(ROOT/'01_educational_models/models')
    output['environment_bytes']=size(ROOT/'venv')
    import torch
    torch.set_num_threads(4)
    from classification import load_models,Classifier,MODEL_FILES
    from ollama_client import OllamaClient
    from answer_generator import generate_answer_result
    from workflow import run_workflow
    from local_config import get_settings
    settings=get_settings();output['active_checkpoint_bytes']=sum((settings.models/n).stat().st_size for n in MODEL_FILES.values())+(settings.models/'mmlu_distilbert/model.safetensors').stat().st_size
    output['cuda_available']=torch.cuda.is_available()
    models_dir=Path(os.getenv('OLLAMA_MODELS',str(Path.home()/'.ollama/models')))
    output['ollama_directory_bytes']=size(models_dir)
    manifest=models_dir/'manifests/registry.ollama.ai/library/qwen2.5/3b'
    if manifest.exists():
        m=json.loads(manifest.read_text());digests={v['digest'] for v in [m['config'],*m['layers']]}
        output['active_ollama_disk_bytes']=sum((models_dir/'blobs'/d.replace(':','-')).stat().st_size for d in digests)
    try: output['ollama_resident_before']=requests.get(settings.ollama_url+'/api/ps',timeout=5).json()
    except requests.RequestException: output['ollama_resident_before']='Unavailable'
    start=time.perf_counter();bundle=load_models();output['checkpoint_load_seconds']=time.perf_counter()-start
    output['python_cold_to_loaded_seconds']=time.perf_counter()-started
    startup_end=len(samples)
    class Recorder(OllamaClient):
        def __init__(self): super().__init__();self.calls=[];self.lock=threading.Lock()
        def generate(self,prompt,**kwargs):
            with self.lock:
                if len(self.calls)>=40: raise RuntimeError('Smoke call budget exceeded')
            t=time.perf_counter()
            try: return super().generate(prompt,**kwargs)
            finally:
                with self.lock: self.calls.append(dict(seconds=time.perf_counter()-t,metadata=self.last_generation,answer=kwargs.get('answer',False)))
    client=Recorder();engine=Classifier(bundle,client=client)
    from streamlit.testing.v1 import AppTest
    from visual_learning import build_visual
    from visual_learning.rendering import render_visual,frame_count
    for ident,q in QUESTIONS[:1] if args.memory_recheck else QUESTIONS:
        t=time.perf_counter();n=len(client.calls)
        with patch('classification.load_models',return_value=bundle),patch('classification.Classifier',return_value=engine),patch('answer_generator.generate_answer_result',side_effect=lambda *a,**kw:generate_answer_result(*a,client=client,**kw)):
            app=AppTest.from_file(str(ROOT/'01_educational_models/src/unified_classifier_app.py')).run(timeout=60)
            app.text_area[0].input(q).run();app.button(key='submit_question').click().run(timeout=600)
            row=dict(id=ident,question=q,seconds=time.perf_counter()-t,calls=len(client.calls)-n,result=app.session_state['workflow_result'],errors=[e.value for e in app.error],exceptions=[e.message for e in app.exception],images=len(app.image),downloads=len(app.get('download_button')))
            if app.slider:
                n=len(client.calls);app.slider[0].set_value(int(app.slider[0].max)).run(timeout=60)
                row['slider_extra_calls']=len(client.calls)-n
        visual=build_visual(q)
        if visual.spec:
            rendered=render_visual(visual.spec,frame_count(visual.spec)-1)
            for ext,data in [('png',rendered.png),('svg',rendered.svg)]: (args.output.parent/(ident+'.'+ext)).write_bytes(data)
            row['visual_facts']=rendered.facts
        output['rows'].append(row);save();print('Fresh example:',ident,round(row['seconds'],2),'seconds;',row['calls'],'calls',flush=True)
    for count in (() if args.memory_recheck else (1,2,3)):
        def work(i):
            q=f'Plot y=x^2-2*x-{count+i+2} with roots and tangent at x=0.'
            t=time.perf_counter();result=run_workflow(q,engine,lambda *a:generate_answer_result(*a,client=client,prefer_local=True),{})
            return dict(seconds=time.perf_counter()-t,error=result['error'],status=(result.get('answer') or {}).get('status'))
        t=time.perf_counter();n=len(client.calls)
        with ThreadPoolExecutor(max_workers=count) as pool: rows=list(pool.map(work,range(count)))
        output['concurrency'].append(dict(sessions=count,wall_seconds=time.perf_counter()-t,calls=len(client.calls)-n,rows=rows));save();print('Concurrent sessions:',count,rows,flush=True)
    for app_name,source in ([] if args.memory_recheck else [('student','unified_classifier_app.py'),('educator','annotation_dashboard.py')]):
        with socket.socket() as port: port.bind(('127.0.0.1',0));number=port.getsockname()[1]
        env=os.environ.copy();env['ROBOVAANI_ANNOTATION_DB']=str(args.output.parent/'isolated_annotation.sqlite3')
        log=(args.output.parent/(app_name+'_server.log')).open('w');t=time.perf_counter()
        process=subprocess.Popen([sys.executable,'-m','streamlit','run',str(ROOT/'01_educational_models/src'/source),'--server.address=127.0.0.1','--server.port='+str(number),'--server.headless=true'],cwd=ROOT,env=env,stdout=log,stderr=log,creationflags=getattr(subprocess,'CREATE_NO_WINDOW',0))
        ready=False
        try:
            for _ in range(100):
                try:
                    if requests.get(f'http://127.0.0.1:{number}/_stcore/health',timeout=1).status_code==200: ready=True;break
                except requests.RequestException: pass
                time.sleep(.2)
            health=time.perf_counter()-t
        finally:
            t=time.perf_counter();process.terminate()
            try:process.wait(timeout=10)
            except subprocess.TimeoutExpired:process.kill();process.wait(timeout=5)
            log.close()
        output['servers'].append(dict(app=app_name,health_ready=ready,health_seconds=health,shutdown_seconds=time.perf_counter()-t))
    stop.set();thread.join(timeout=2)
    output['calls']=client.calls
    output['startup_peak_python_rss']=max(r['python_rss'] for r in samples[:startup_end])
    output['peak_python_rss']=max(r['python_rss'] for r in samples)
    output['peak_ollama_rss']=max(r['ollama_rss'] for r in samples)
    output['peak_combined_rss']=max(r['python_rss']+r['ollama_rss'] for r in samples)
    output['peak_machine_cpu_percent']=max(r['machine_cpu_percent'] for r in samples)
    output['minimum_system_available']=min(r['system_available'] for r in samples)
    save();print('Measurements complete',flush=True)


if __name__=='__main__': main()
