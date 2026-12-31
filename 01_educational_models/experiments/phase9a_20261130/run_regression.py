from pathlib import Path
import os,sys,subprocess,json,time
D=Path(r'C:\Users\vansh\Documents\Codex\robovaani-model-research');E=D/'01_educational_models/experiments/phase9a_20261130'
files=('test_branding.py','test_multilingual_phase9a.py','test_visual_learning.py','test_organic_visuals.py','test_universal_visual_commands.py','test_universal_visual_ui.py','test_multimodal.py','test_anatomical_quality.py','test_curriculum_rag.py','test_phase6b_reliability.py','test_annotation_phase3b.py','test_anatomy_voice_ui.py','test_anatomy_commands.py','test_anatomy_speech_context.py','test_highlight_visibility.py','test_anatomy_ray_optics.py','test_anatomy_teaching.py','test_phase8a_quality.py','test_streamlit_app.py')
args=[sys.executable,'-B','-m','pytest','-q','-p','no:cacheprovider','-m','not integration',*[str(D/'tests'/n) for n in files],'--junitxml='+str(E/'regression.xml'),'--basetemp='+str(E/'test_tmp')]
start=time.perf_counter()
with (E/'regression.log').open('w',encoding='utf-8') as f:
 p=subprocess.run(args,cwd=D,env=dict(os.environ,PYTHONDONTWRITEBYTECODE='1',PYTHONUTF8='1',HF_HUB_OFFLINE='1',ROBOVAANI_ANNOTATION_DB=str(E/'test_annotation.sqlite')),stdout=f,stderr=subprocess.STDOUT)
(E/'regression_run.json').write_text(json.dumps(dict(exit_code=p.returncode,seconds=time.perf_counter()-start,command=args),indent=2),encoding='utf-8')
print((E/'regression.log').read_text('utf-8')[-7000:])
