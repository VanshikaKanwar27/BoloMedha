"""Paired validation-only numeric evaluation; no access to official test data."""
import json
import re
from fractions import Fraction
from pathlib import Path
import time
from .rights import sha,within,write_json
from .sft import load_config,verified_checkpoint

FINAL_INSTRUCTION='Finish with a separate line: Final answer: <one numeric result>. State uncertainty if the supplied information is insufficient.'


def numeric_final(text):
    matches=re.findall(r'(?:Final answer\s*:|####)\s*([^\n]+)',text,re.I)
    if not matches: return None
    value=matches[-1].strip().strip('$').strip().rstrip('.')
    if len(value)>80 or not re.fullmatch(r'[-+]?(?:\d{1,3}(?:,\d{3})+|\d+)(?:\.\d+)?(?:/\d+)?',value): return None
    try: return str(Fraction(value.replace(',','')))
    except (ValueError,ZeroDivisionError): return None


def evaluate(base,candidate,config_path,bundle,fingerprint,output):
    # Gate before any base weights are loaded. Synthetic smoke is not eligible.
    candidate=within(candidate);output=within(output)
    run=json.loads((candidate/'run.json').read_text())
    if (run['kind']!='pretrained_qwen_lora' or run['status']!='trained_adapter_not_promoted'
            or not run.get('base_weights_loaded') or not run['gradient_training_occurred']):
        raise ValueError('A genuinely trained pretrained adapter is required for this evaluation.')
    if output.exists(): raise ValueError('Use a new evaluation file; preserve previous results.')
    config=load_config(config_path)
    if config!=run['config']: raise ValueError('Candidate configuration changed.')
    if sha((candidate/'adapter/adapter_model.safetensors').read_bytes())!=run['adapter_sha256']: raise ValueError('Adapter changed.')
    import torch
    if not torch.cuda.is_available(): raise ValueError('No suitable CUDA GPU for the paired evaluation.')
    from transformers import AutoTokenizer,AutoModelForCausalLM
    from peft import PeftModel
    from .gpu_pilot import load_portable
    from .ingestion import jsonl_rows
    base=verified_checkpoint(base,config,weights=True)
    tokenizer=AutoTokenizer.from_pretrained(base,local_files_only=True,trust_remote_code=False)
    load_portable(bundle,tokenizer,512,fingerprint)
    rows=jsonl_rows(Path(bundle)/'validation.jsonl')[:64]
    model=AutoModelForCausalLM.from_pretrained(base,local_files_only=True,trust_remote_code=False,dtype=torch.float16).to('cuda')
    model=PeftModel.from_pretrained(model,candidate/'adapter',is_trainable=False).eval()
    result=dict(scope='Validation only; final test evaluation is not authorized by this command.',
        base_model=config['base_model'],revision=config['revision'],bundle_sha256=fingerprint,
        candidate_sha256=run['adapter_sha256'],questions=[r['question_id'] for r in rows],modes={},
        generation=dict(do_sample=False,max_new_tokens=256,dtype='float16',system_suffix=FINAL_INSTRUCTION),
        implementation_sha256=sha(Path(__file__).read_bytes()),
        human_reasoning_review=None,hallucination_review=None,unsupported_assumption_review=None,
        missing_information_assessment='Not measured by complete GSM8K examples; requires independent reviewed probes.')
    write_json(output,result)
    for mode in ('base','adapter'):
        predictions=[];torch.cuda.reset_peak_memory_stats()
        for row in rows:
            prompt=[dict(m) for m in row['messages'][:2]]
            prompt[0]['content']+='\n'+FINAL_INSTRUCTION
            inputs=tokenizer.apply_chat_template(prompt,tokenize=True,add_generation_prompt=True,return_dict=True,return_tensors='pt').to('cuda')
            torch.cuda.synchronize();started=time.perf_counter()
            with torch.inference_mode():
                if mode=='base':
                    with model.disable_adapter(): generated=model.generate(**inputs,do_sample=False,max_new_tokens=256)
                else: generated=model.generate(**inputs,do_sample=False,max_new_tokens=256)
            torch.cuda.synchronize();elapsed=time.perf_counter()-started
            answer=tokenizer.decode(generated[0,inputs['input_ids'].shape[-1]:],skip_special_tokens=True)
            reference=numeric_final(row['messages'][2]['content']);predicted=numeric_final(answer)
            predictions.append(dict(id=row['question_id'],response=answer,expected=reference,predicted=predicted,
                exact_match=reference is not None and predicted==reference,seconds=elapsed,
                reached_generation_limit=generated.shape[-1]-inputs['input_ids'].shape[-1]>=256))
        result['modes'][mode]=dict(exact_match=sum(p['exact_match'] for p in predictions)/len(predictions),
            n=len(predictions),predictions=predictions,peak_vram_bytes=torch.cuda.max_memory_allocated())
        write_json(output,result)
    return result
