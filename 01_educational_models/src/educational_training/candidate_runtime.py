"""Explicit evaluation-only loading. Production imports none of this module."""
import json
from pathlib import Path
from .rights import WORK, sha, within


def classifier(path, *, enabled=False,task='subject'):
    if not enabled: raise ValueError('Candidate inference is disabled by default.')
    path=within(path,WORK/'candidates')
    result=json.loads((path.parent/'results.json').read_text(encoding='utf-8'))
    if result['status']!='trained_candidate_not_promoted' or result['task']!=task or task not in ('subject','chapter','difficulty','exam'):
        raise ValueError('A source-domain diagnostic cannot serve as a production classifier.')
    entry=next((r for r in result['candidates'] if Path(r['artifact']).resolve()==path),None)
    if not entry or sha(path.read_bytes())!=entry['artifact_sha256']:
        raise ValueError('Candidate checkpoint integrity failed.')
    # Only project-created, locally trusted joblib files may reach deserialization.
    import joblib
    model=joblib.load(path)
    from annotation_data import SUBJECTS,DIFFICULTIES,load_release
    expected=(set(SUBJECTS) if task=='subject' else set(DIFFICULTIES) if task=='difficulty' else
              {'Foundation','NCERT/Board','JEE','NEET','Olympiad'} if task=='exam' else set(result['checks']['required_labels']))
    if task=='chapter':
        tax=load_release().taxonomy
        if any(key not in tax or tax[key]['subject']!=result['subject'] for key in expected):
            raise ValueError('Candidate chapters do not match the frozen curriculum.')
    if set(model.classes_)!=expected: raise ValueError('Candidate label mapping does not match its declared task.')
    return model


def adapter(base_path,candidate,config_path,*,enabled=False):
    if not enabled: raise ValueError('Adapter inference is disabled by default.')
    from .sft import load_config,verified_checkpoint
    candidate=within(candidate,WORK/'candidates')
    run=json.loads((candidate/'run.json').read_text(encoding='utf-8'))
    if run['status']!='trained_adapter_not_promoted' or run['kind']!='pretrained_qwen_lora' or not run['gradient_training_occurred']:
        raise ValueError('No trained pretrained-Qwen educational adapter is eligible. Synthetic smoke adapters are rejected.')
    config=load_config(config_path)
    if config!=run['config']: raise ValueError('Adapter/base configuration mismatch.')
    base_path=verified_checkpoint(base_path,config,weights=True)
    if sha((candidate/'adapter/adapter_model.safetensors').read_bytes())!=run['adapter_sha256']:
        raise ValueError('Adapter integrity failed.')
    from transformers import AutoModelForCausalLM
    from peft import PeftModel
    base=AutoModelForCausalLM.from_pretrained(base_path,local_files_only=True,trust_remote_code=False)
    return PeftModel.from_pretrained(base,candidate/'adapter',is_trainable=False).eval()
