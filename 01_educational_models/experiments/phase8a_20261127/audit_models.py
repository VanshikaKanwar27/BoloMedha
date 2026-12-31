import sys,json,csv,hashlib
from pathlib import Path
stage=Path(__file__).parent;work=Path(r'C:\Users\vansh\Documents\Codex\robovaani-model-research');sys.path.insert(0,str(work/'01_educational_models/src'))
import joblib
from evaluation_utils import metrics
def sha(p):
    with p.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
models=work/'01_educational_models/models';config=json.loads((models/'mmlu_distilbert/config.json').read_text())
out={'subject_architecture':{k:config.get(k) for k in ['architectures','model_type','n_layers','dim','hidden_dim','n_heads','id2label','_name_or_path']},'classifiers':{}}
for key,name in [('mathematics','jee_math_topic_balanced_logistic_regression.joblib'),('physics','jee_physics_topic_balanced.joblib'),('difficulty','jee_difficulty_balanced.joblib')]:
    m=joblib.load(models/name)
    out['classifiers'][key]={'checkpoint':str(models/name),'sha256':sha(models/name),'type':type(m).__name__,'steps':[{ 'name':n,'architecture':type(step).__name__} for n,step in m.steps] if hasattr(m,'steps') else None,'classes':list(map(str,m.classes_))}
historical=work/'01_educational_models/experiments/phase6d_20261107_baseline/baseline.json';saved=json.loads(historical.read_text())
out['historical_exposed_metrics']={}
for name,entry in saved['models'].items():
    predictions=entry['predictions'];score=metrics([r['expected'] for r in predictions],[r['predicted'] for r in predictions],entry['confusion_labels'])
    p=Path(entry['test_path']);checkpoint=Path(entry['checkpoint_path'])
    with p.open(encoding='utf-8-sig',newline='') as f:rows=list(csv.DictReader(f))
    binding=len(rows)==len(predictions) and all(hashlib.sha256(r['question'].encode()).hexdigest()==v['question_sha256'] for r,v in zip(rows,predictions))
    out['historical_exposed_metrics'][name]={'recomputed':score,'checkpoint_unchanged':sha(checkpoint)==entry['checkpoint_sha256'],'dataset_unchanged':sha(p)==entry['test_sha256'],'predictions_bound_to_rows':binding,'qualification':saved['status']}
out['recent_integration']={'source':'phase7e_closure_20261127 integration evidence','initial_passed':17,'initial_failed':3,'targeted_failed_checks_passed_after_reporting_fix':3,'quality_rubric':'No educator scores; schema/status/repeat prevention checks only.'}
(stage/'model_audit.json').write_text(json.dumps(out,indent=2));print(json.dumps({'architectures':out['classifiers'],'historical':{k:{'n':v['recomputed']['n'],'accuracy':v['recomputed']['accuracy'],'macro_f1':v['recomputed']['macro_f1'],'unchanged':v['checkpoint_unchanged'] and v['dataset_unchanged'] and v['predictions_bound_to_rows']} for k,v in out['historical_exposed_metrics'].items()}},indent=2))
