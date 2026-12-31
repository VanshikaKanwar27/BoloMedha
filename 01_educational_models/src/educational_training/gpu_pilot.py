"""Portable genuine-pretrained pilot. No cloud provisioning, upload or random model.

Run --help. Prepare locally; transfer only after human authorization. On a GPU
host create a fresh environment and install training/requirements-qlora.txt.
The bundle contains only approved public GSM8K train/validation examples.
"""
import argparse
import json
from pathlib import Path
import shutil
import time
from importlib.metadata import version,PackageNotFoundError

from .rights import WORK,MODEL_REVISIONS,sha,within,write_json
from .sft import conversation,load_config,load_sft_data,tokenize_example,verified_checkpoint
from .ingestion import load_prepared,jsonl_rows,normalize,arithmetic_reference_check

FORMAT='phase8b-public-gsm8k-pilot-v1'


def hardware():
    import torch
    import psutil
    versions={}
    for name in ('torch','transformers','trl','peft','accelerate','bitsandbytes'):
        try: versions[name]=version(name)
        except PackageNotFoundError: versions[name]=None
    return dict(cuda_available=torch.cuda.is_available(),cuda_runtime=torch.version.cuda,
        host_ram_bytes=psutil.virtual_memory().total,versions=versions,
        devices=[dict(name=torch.cuda.get_device_name(i),total_vram_bytes=torch.cuda.get_device_properties(i).total_memory,
                      free_vram_bytes=torch.cuda.mem_get_info(i)[0]) for i in range(torch.cuda.device_count())],
        qualification='CPU library compatibility was tested previously. CUDA/bitsandbytes execution is unverified until a real GPU run succeeds.')


def prepare(prepared,sft_directory,tokenizer_path,output):
    from transformers import AutoTokenizer
    config=load_config(WORK/'qwen_lora_config.json')
    tokenizer=AutoTokenizer.from_pretrained(verified_checkpoint(tokenizer_path,config),local_files_only=True,trust_remote_code=False)
    tokenized,excluded=load_sft_data(sft_directory,tokenizer,512)
    canonical,proof=load_prepared(prepared)
    meta=json.loads((Path(sft_directory)/'manifest.json').read_text())
    if proof['records_sha256']!=meta['records_sha256']: raise ValueError('Source versions differ.')
    canonical={r['question_id']:r for r in canonical};selected={};eligible={}
    for split,limit in [('train',256),('validation',128)]:
        valid=[]
        for r in jsonl_rows(Path(sft_directory)/(split+'.jsonl')):
            if r!=conversation(canonical[r['question_id']]): raise ValueError('Modified source reference.')
            try: tokenize_example(tokenizer,r['messages'],512)
            except ValueError: continue
            valid.append(r)
        eligible[split]=len(valid)
        selected[split]=sorted(valid,key=lambda r:sha(('pilot42|'+r['question_id']).encode()))[:limit]
    if eligible!={k:len(v) for k,v in tokenized.items()}: raise ValueError('Eligibility counts disagree.')
    output=within(output);output.mkdir(parents=True,exist_ok=False)
    files={}
    for split,rows in selected.items():
        p=output/(split+'.jsonl');p.write_text(''.join(json.dumps(r,ensure_ascii=True)+'\n' for r in rows),encoding='utf-8')
        files[p.name]=sha(p.read_bytes())
    acquisition=json.loads((Path(proof['acquisition'])/'acquisition.json').read_text())
    licence=Path(proof['acquisition'])/'gsm8k/license.txt'
    shutil.copyfile(licence,output/'LICENSE.gsm8k.txt');files['LICENSE.gsm8k.txt']=sha(licence.read_bytes())
    manifest=dict(format=FORMAT,files=files,base_model=config['base_model'],revision=config['revision'],
        eligible_pool=eligible,pilot_counts={k:len(v) for k,v in selected.items()},max_length=512,
        source=acquisition['sources']['gsm8k']['metadata'],
        source_train_sha256=acquisition['sources']['gsm8k']['files']['train.jsonl']['sha256'],
        prepared_sha256=proof['records_sha256'],protected_screening_signature=proof['protected_signature'],
        exposure='No official test examples included. Protected-text screening was performed locally; private exclusion text is not exported.',
        verification='Publisher human references with arithmetic-annotation checks, not educator gold.',
        upload_authorized=False)
    write_json(output/'manifest.json',manifest)
    digest=sha((output/'manifest.json').read_bytes())
    # Export a strict code/config allowlist, never the repository datasets,
    # annotation DB, evaluation text, secrets, production models or environments.
    runtime=output/'runtime/01_educational_models'
    (runtime/'src/educational_training').mkdir(parents=True)
    (runtime/'training').mkdir()
    for name in ('__init__.py','rights.py','ingestion.py','sft.py','gpu_pilot.py','pilot_evaluation.py'):
        shutil.copyfile(Path(__file__).with_name(name),runtime/'src/educational_training'/name)
    for name in ('annotation_data.py','rag_permissions.py'):
        shutil.copyfile(Path(__file__).parent.parent/name,runtime/'src'/name)
    for name in ('qwen_lora_config.json','requirements-sft.txt','requirements-qlora.txt','run_gpu_pilot.py','setup_gpu_env.sh'):
        shutil.copyfile(WORK/name,runtime/'training'/name)
    write_json(output/'runtime_hashes.json',{str(p.relative_to(output)):sha(p.read_bytes()) for p in runtime.rglob('*') if p.is_file()})
    print(json.dumps(dict(bundle=str(output),manifest_sha256=digest,eligible=eligible,pilot=manifest['pilot_counts'],uploaded=False),indent=2),flush=True)
    return manifest,digest


def load_portable(directory,tokenizer,maximum,expected_sha256):
    directory=Path(directory).resolve()  # Read-only input may sit beside a relocated runtime; fingerprint is mandatory.
    if sha((directory/'manifest.json').read_bytes())!=expected_sha256:
        raise ValueError('Explicit approved bundle fingerprint does not match.')
    m=json.loads((directory/'manifest.json').read_text())
    if (m['format']!=FORMAT or m['base_model']!='Qwen/Qwen2.5-1.5B-Instruct'
        or m['revision']!=MODEL_REVISIONS[m['base_model']] or m['source']['license']!='MIT'
        or m['source']['publisher']!='OpenAI' or maximum!=m['max_length']
        or set(m['files'])!={'train.jsonl','validation.jsonl','LICENSE.gsm8k.txt'}):
        raise ValueError('Unapproved portable source, revision or split inventory.')
    for name,digest in m['files'].items():
        if sha((directory/name).read_bytes())!=digest: raise ValueError('Portable file changed.')
    if 'Copyright (c) 2021 OpenAI' not in (directory/'LICENSE.gsm8k.txt').read_text(): raise ValueError('Missing attribution.')
    ids=set();families={};numeric={};result={}
    for split in ('train','validation'):
        result[split]=[]
        for row in jsonl_rows(directory/(split+'.jsonl')):
            if (not row['question_id'].startswith('gsm8k:train:') or row['question_id'] in ids
                or row['split']!=split or row['source']!='gsm8k' or row['subject']!='Mathematics'
                or row['license']!='MIT' or row['answer_verification']!='publisher_human_reference_arithmetic_annotations_checked'
                or not arithmetic_reference_check(row['messages'][2]['content'])):
                raise ValueError('Ineligible, duplicate or reserved example.')
            ids.add(row['question_id'])
            for mapping,key in [(families,row['question_family_id']),(numeric,normalize(row['messages'][1]['content'],True))]:
                if key in mapping and mapping[key]!=split: raise ValueError('Question family crosses splits.')
                mapping[key]=split
            result[split].append(tokenize_example(tokenizer,row['messages'],maximum))
        if len(result[split])!=m['pilot_counts'][split] or len(result[split])<10: raise ValueError('Pilot inventory mismatch.')
    return result,{}


def acquire_base(output,approve=False):
    if not approve: raise ValueError('Multi-gigabyte weight download requires explicit approval.')
    if not hardware()['cuda_available']: raise ValueError('No CUDA GPU; weight download not started.')
    from huggingface_hub import snapshot_download
    output=within(output)
    if output.exists(): raise ValueError('Use a new base checkpoint directory.')
    repo='Qwen/Qwen2.5-1.5B-Instruct';revision=MODEL_REVISIONS[repo]
    snapshot_download(repo_id=repo,revision=revision,local_dir=output,
        allow_patterns=['*.safetensors','model.safetensors.index.json','config.json','generation_config.json','tokenizer.json','tokenizer_config.json','LICENSE'])
    files={p.name:dict(sha256=sha(p.read_bytes()),bytes=p.stat().st_size) for p in output.iterdir() if p.is_file()}
    write_json(output/'provenance.json',dict(base_model=repo,revision=revision,weights_downloaded=True,files=files))


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('action',choices=['prepare','preflight','acquire-base','train','evaluate-validation'])
    p.add_argument('--prepared',default=str(WORK/'prepared/phase8_20261101'))
    p.add_argument('--sft-directory',default=str(WORK/'prepared/phase8_20261101_sft'))
    p.add_argument('--tokenizer',default=str(WORK/'tokenizers/qwen2_5_1_5b'))
    p.add_argument('--config',default=str(WORK/'qwen_lora_config.json'))
    p.add_argument('--output');p.add_argument('--bundle');p.add_argument('--bundle-sha256');p.add_argument('--base-path');p.add_argument('--resume')
    p.add_argument('--candidate')
    p.add_argument('--approve-weight-download',action='store_true')
    a=p.parse_args()
    if a.action=='prepare': prepare(a.prepared,a.sft_directory,a.tokenizer,a.output)
    elif a.action=='preflight':
        result=hardware();result['status']='gpu_available_not_yet_training_validated' if result['cuda_available'] else 'blocked_no_cuda'
        if a.output: write_json(within(a.output),result)
        print(json.dumps(result,indent=2))
    elif a.action=='acquire-base': acquire_base(a.output,a.approve_weight_download)
    elif a.action=='evaluate-validation':
        from .pilot_evaluation import evaluate
        evaluate(a.base_path,a.candidate,a.config,a.bundle,a.bundle_sha256,a.output)
    else:
        if not a.bundle or not a.bundle_sha256: p.error('Training requires an approved local bundle and its explicit fingerprint.')
        from .sft import train
        train(a.config,a.output,a.tokenizer,sft_directory=a.bundle,base_path=a.base_path,
              data_sha256=a.bundle_sha256,resume=a.resume)


if __name__=='__main__':main()
