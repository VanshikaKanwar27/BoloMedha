"""Preserve the stopped partial arm, then evaluate one final source version."""
import subprocess,sys,os,time,json,shutil
from pathlib import Path
s=Path(__file__).parent.resolve();w=Path(r'C:\Users\vansh\Documents\Codex\robovaani-model-research');env=os.environ.copy();env.update(PYTHONDONTWRITEBYTECODE='1',PYTHONIOENCODING='utf-8')
partial=s/'partial_after_before_quantity_guard'
assert not partial.exists(),'Do not silently repeat or overwrite prior evidence.'
old=(s/'after').resolve();assert old.parent==s and partial.resolve().parent==s
assert not json.loads((old/'metadata.json').read_text()).get('completed'),'Do not replace a completed arm.'
old.rename(partial)
for name in ['after_inference.log','after_inference_run.json']:
    source=s/name;target=partial/name
    assert source.resolve().is_relative_to(s) and target.resolve().is_relative_to(s)
    if source.exists():source.rename(target)
(partial/'STOP_REASON.json').write_text(json.dumps({'reason':'False unit-equality failure on a symbolic F=ma substitution. All 12 completed rows retained, excluded from final paired comparison. In-flight next call was interrupted and is not counted.','counts_as_final_arm':False},indent=2))
def run(name,args,timeout):
    print('START',name,flush=True);start=time.time()
    with (s/(name+'.log')).open('w',encoding='utf-8') as log:
        try:p=subprocess.run([sys.executable,'-B',*args],cwd=w,env=env,stdout=log,stderr=subprocess.STDOUT,timeout=timeout);code=p.returncode
        except subprocess.TimeoutExpired:code=124
    (s/(name+'_run.json')).write_text(json.dumps(dict(exit_code=code,seconds=time.time()-start),indent=2));print('END',name,'code',code,flush=True)
    if code:print((s/(name+'.log')).read_text(encoding='utf-8',errors='replace')[-7000:],flush=True);raise SystemExit(code)
run('final_focused',['-m','pytest','tests/test_phase8a_quality.py','tests/test_answer_phase1.py::test_quantity_equalities_reject_wrong_dimensions_but_allow_prefix_conversion','-q','-p','no:cacheprovider','--junitxml='+str(s/'final_focused.xml')],300)
run('source_check',[str(s/'apply_improvements.py'),'verify'],120)
run('after_inference',[str(s/'run_arm.py'),'after'],5400)
run('scoring',[str(s/'score_pilot.py')],120)
run('final_offline_tests',['-m','pytest','-m','not integration','-q','-p','no:cacheprovider','--junitxml='+str(s/'final_offline_tests.xml')],1800)
run('live_streamlit',[str(s/'live_streamlit_smoke.py')],2400)
run('summary',[str(s/'summarize_comparison.py')],120)
print('FINAL COMPARISON AND VERIFICATION COMPLETE',flush=True)
