"""Local-only Qwen LoRA/QLoRA runner with explicit data and hardware gates.

The synthetic smoke branch initializes a tiny random Qwen architecture. It is
an optimizer/masking/checkpoint test, never a pretrained educational model.
"""
import argparse
from collections import Counter
import json
from pathlib import Path
import time

from .ingestion import jsonl_rows, load_prepared
from .rights import MODEL_REVISIONS, WORK, sha, within, write_json

SYSTEM = 'You are RoboVaani, an educational assistant that provides accurate, clear and age-appropriate explanations.'
SPECIAL = ('<|im_start|>', '<|im_end|>', '<|endoftext|>')


def conversation(row):
    if (row['split'] not in ('train','validation','test') or row['quality_flags']
            or row['answer_verification'] != 'publisher_human_reference_arithmetic_annotations_checked'
            or not row['worked_explanation']):
        raise ValueError('SFT requires a complete permitted human reference with checked arithmetic annotations.')
    answer = row['worked_explanation'].replace('####', 'Final answer:')
    if any(token in row['question']+answer for token in SPECIAL):
        raise ValueError('Reserved chat control token in source text.')
    return dict(question_id=row['question_id'], messages=[dict(role='system',content=SYSTEM),
        dict(role='user',content=row['question']),dict(role='assistant',content=answer)],
        subject=row['subject'],chapter=row['chapter'],difficulty=row['difficulty'],exam_type=row['exam_type'],
        source=row['source'],source_url=row['source_url'],license=row['license'],attribution=row['attribution'],
        answer_verification=row['answer_verification'],verification_status=row['verification_status'],
        question_family_id=row['question_family_id'],source_paper_id=row['source_paper_id'],split=row['split'])


def export_sft(prepared, output):
    rows, manifest = load_prepared(prepared)
    output=within(output);output.mkdir(parents=True,exist_ok=False)
    examples=[];excluded=Counter()
    for row in rows:
        try: examples.append(conversation(row))
        except ValueError as exc: excluded[str(exc)] += 1
    files={}
    for split in ('train','validation','test'):
        path=output/(split+'.jsonl');subset=[r for r in examples if r['split']==split]
        path.write_text(''.join(json.dumps(r,ensure_ascii=True)+'\n' for r in subset),encoding='utf-8')
        files[split]=dict(rows=len(subset),sha256=sha(path.read_bytes()),
                          subjects=dict(Counter(r['subject'] for r in subset)))
    result=dict(status='source_reference_candidates_not_educator_gold',prepared=str(Path(prepared).resolve()),
        records_sha256=manifest['records_sha256'],files=files,excluded=dict(excluded),educator_gold=0,
        coverage='Mathematics foundation arithmetic only. No reliable science, CS worked explanations, chapter, difficulty or exam labels manufactured.',
        verification_limit='Arithmetic annotations checked, not the complete natural-language reasoning or pedagogical correctness. Publisher human references remain subject to errors.')
    write_json(output/'manifest.json',result);print(json.dumps(result,indent=2),flush=True)
    return result


def tokenize_example(tokenizer, messages, maximum=512):
    if not 16 <= maximum <= 4096 or [m['role'] for m in messages] != ['system','user','assistant']:
        raise ValueError('Expected one bounded system/user/assistant exchange.')
    if any(any(t in m['content'] for t in SPECIAL) for m in messages):
        raise ValueError('Reserved chat control token in source text.')
    # Transformers 5 defaults to BatchEncoding, while masking needs token lists.
    prefix=tokenizer.apply_chat_template(messages[:2],tokenize=True,add_generation_prompt=True,return_dict=False)
    ids=tokenizer.apply_chat_template(messages,tokenize=True,add_generation_prompt=False,return_dict=False)
    if ids[:len(prefix)] != prefix or len(ids) <= len(prefix)+1:
        raise ValueError('Chat template has no reliable assistant-response boundary.')
    if len(ids)>maximum: raise ValueError('Overlength example excluded rather than silently truncating its reasoning.')
    return dict(input_ids=ids,attention_mask=[1]*len(ids),labels=[-100]*len(prefix)+ids[len(prefix):])


class ResponseCollator:
    def __init__(self,pad_token_id): self.pad=pad_token_id
    def __call__(self,features):
        import torch
        maximum=max(len(r['input_ids']) for r in features)
        return {k:torch.tensor([r[k]+[fill]*(maximum-len(r[k])) for r in features],dtype=torch.long)
                for k,fill in [('input_ids',self.pad),('attention_mask',0),('labels',-100)]}


def load_config(path):
    config=json.loads(Path(path).read_text(encoding='utf-8'))
    if (config.get('base_model') != 'Qwen/Qwen2.5-1.5B-Instruct'
            or config.get('revision') != MODEL_REVISIONS[config['base_model']]
            or config.get('license') != 'Apache-2.0' or config.get('download_weights') is not False
            or config.get('push_to_hub') is not False or config.get('report_to') != 'none'):
        raise ValueError('Only the reviewed Apache-2.0 local checkpoint configuration is enabled.')
    for key,limit in [('rank',64),('alpha',128),('batch_size',8),('gradient_accumulation_steps',128),
                      ('max_length',4096),('max_steps',10000),('eval_steps',1000),('save_steps',1000)]:
        if type(config.get(key)) is not int or not 1<=config[key]<=limit: raise ValueError('Invalid training configuration: '+key)
    if not 0 < config['learning_rate'] <= .001 or not 0 <= config['dropout'] < 1:
        raise ValueError('Invalid learning rate or dropout.')
    if config['target_modules'] != ['q_proj','v_proj']: raise ValueError('Unreviewed adapter target modules.')
    return config


def verified_checkpoint(path,config,weights=False):
    """No Hub downloads, trust_remote_code, or unbound local model substitution."""
    path=Path(path).resolve()
    proof=json.loads((path/'provenance.json').read_text(encoding='utf-8'))
    if proof['base_model']!=config['base_model'] or proof['revision']!=config['revision']:
        raise ValueError('Local model/tokenizer identity does not match the pinned base.')
    for name,entry in proof['files'].items():
        target=(path/name).resolve()
        if not target.is_relative_to(path) or sha(target.read_bytes()) != entry['sha256']:
            raise ValueError('Local checkpoint/tokenizer failed integrity validation.')
    if 'Apache License' not in (path/'LICENSE').read_text(encoding='utf-8'):
        raise ValueError('Expected Apache licence evidence.')
    if weights and (proof.get('weights_downloaded') is not True or not any(name.endswith('.safetensors') for name in proof['files'])):
        raise ValueError('No approved Transformers weight checkpoint is available; an Ollama blob is not a substitute.')
    return path


def load_sft_data(directory,tokenizer,maximum,expected_manifest_sha256=None):
    directory=Path(directory).resolve();meta=json.loads((directory/'manifest.json').read_text(encoding='utf-8'))
    if meta.get('format')=='phase8b-public-gsm8k-pilot-v1':
        from .gpu_pilot import load_portable
        return load_portable(directory,tokenizer,maximum,expected_manifest_sha256)
    directory=within(directory)
    canonical,prepared=load_prepared(meta['prepared'])
    if meta['records_sha256']!=prepared['records_sha256']: raise ValueError('SFT source version changed.')
    lookup={r['question_id']:r for r in canonical};result={};excluded={}
    for split in ('train','validation'):
        path=directory/(split+'.jsonl')
        if sha(path.read_bytes())!=meta['files'][split]['sha256']: raise ValueError('SFT data changed.')
        result[split]=[];excluded[split]=Counter()
        for row in jsonl_rows(path):
            if row != conversation(lookup[row['question_id']]) or row['split']!=split:
                raise ValueError('SFT example was changed or crossed a protected split.')
            try: result[split].append(tokenize_example(tokenizer,row['messages'],maximum))
            except ValueError as exc: excluded[split][str(exc)] += 1
        if len(result[split])<10: raise ValueError('Too few complete bounded SFT examples: '+split)
    return result,{k:dict(v) for k,v in excluded.items()}


def _train(config_path, output, tokenizer_path, *, sft_directory=None, base_path=None,
          smoke=False,resume=None,data_sha256=None):
    import torch
    from importlib.metadata import version
    config=load_config(config_path)
    output=within(output)
    if output.exists() and resume is None: raise ValueError('Use a new candidate directory; no checkpoint overwrites.')
    if resume:
        resume=Path(resume).resolve()
        if not resume.is_relative_to(output) or not (resume/'trainer_state.json').is_file(): raise ValueError('Resume only an existing checkpoint within this experiment.')
        saved=json.loads((output/'run.json').read_text(encoding='utf-8'))
        if saved['config']!=config or saved['kind']!=('synthetic_random_qwen_lora_smoke' if smoke else 'pretrained_qwen_lora'):
            raise ValueError('Resume configuration or experiment kind changed.')
        if saved.get('tokenizer_signature')!=sha((Path(tokenizer_path)/'provenance.json').read_bytes()):
            raise ValueError('Resume tokenizer identity changed.')
        if not smoke and saved.get('sft_signature')!=sha((Path(sft_directory)/'manifest.json').read_bytes()):
            raise ValueError('Resume training dataset identity changed.')
    output.mkdir(parents=True,exist_ok=True)
    run=dict(status='preflight',kind='synthetic_random_qwen_lora_smoke' if smoke else 'pretrained_qwen_lora',
        config=config,pretrained_base_requested=not smoke,base_weights_loaded=False,gradient_training_occurred=False,production_changed=False,
        cuda=torch.cuda.is_available(),weights_downloaded=False,versions={n:version(n) for n in ('torch','transformers','datasets','accelerate')})
    write_json(output/'run.json',run)
    if not smoke and not torch.cuda.is_available():
        run.update(status='blocked',reason='No CUDA GPU. No pretrained weights were downloaded, and no educational Qwen fine-tuning occurred.')
        write_json(output/'run.json',run);print(json.dumps(run,indent=2),flush=True);return run
    from transformers import AutoTokenizer,AutoModelForCausalLM,Qwen2Config,Qwen2ForCausalLM,set_seed
    from peft import LoraConfig,get_peft_model,prepare_model_for_kbit_training
    from trl import SFTConfig,SFTTrainer
    from datasets import Dataset
    set_seed(config['seed']);torch.set_num_threads(4)
    tokenizer_path=verified_checkpoint(tokenizer_path,config)
    tokenizer=AutoTokenizer.from_pretrained(tokenizer_path,local_files_only=True,trust_remote_code=False)
    if tokenizer.pad_token_id is None: raise ValueError('Expected a known padding token.')
    if smoke:
        model=Qwen2ForCausalLM(Qwen2Config(vocab_size=len(tokenizer),hidden_size=16,
            intermediate_size=32,num_hidden_layers=1,num_attention_heads=2,num_key_value_heads=1,
            max_position_embeddings=512,bos_token_id=tokenizer.bos_token_id,eos_token_id=tokenizer.eos_token_id,
            tie_word_embeddings=True,attn_implementation='eager'))
        training=[tokenize_example(tokenizer,[dict(role='system',content=SYSTEM),
            dict(role='user',content='Repeat exactly: '+word),dict(role='assistant',content=word)]) for word in ['coral','amber','violet','cobalt']]
        validation=[tokenize_example(tokenizer,[dict(role='system',content=SYSTEM),
            dict(role='user',content='Repeat exactly: ivory'),dict(role='assistant',content='ivory')])]
        excluded={};steps=2;fourbit=False
    else:
        base_path=verified_checkpoint(base_path,config,weights=True)
        data,excluded=load_sft_data(sft_directory,tokenizer,config['max_length'],data_sha256)
        training,validation=data['train'],data['validation'];steps=config['max_steps'];fourbit=config['load_in_4bit']
        kwargs=dict(local_files_only=True,trust_remote_code=False,dtype=torch.bfloat16 if torch.cuda.is_bf16_supported() else torch.float16)
        if fourbit:
            from transformers import BitsAndBytesConfig
            import bitsandbytes
            kwargs.update(quantization_config=BitsAndBytesConfig(load_in_4bit=True,bnb_4bit_quant_type='nf4',
                bnb_4bit_use_double_quant=True,bnb_4bit_compute_dtype=kwargs['dtype']),device_map={'':torch.cuda.current_device()})
        model=AutoModelForCausalLM.from_pretrained(base_path,**kwargs)
        if (model.config.model_type!='qwen2' or model.config.hidden_size!=1536
            or model.config.num_hidden_layers!=28 or model.config.vocab_size!=151936):
            raise ValueError('Expected the genuine pretrained Qwen2.5-1.5B architecture; random tiny models are not valid for this pilot.')
        if fourbit: model=prepare_model_for_kbit_training(model,use_gradient_checkpointing=config['gradient_checkpointing'])
    run['base_weights_loaded']=not smoke
    model.config.use_cache=False
    model=get_peft_model(model,LoraConfig(r=2 if smoke else config['rank'],lora_alpha=4 if smoke else config['alpha'],
        lora_dropout=0 if smoke else config['dropout'],target_modules=config['target_modules'],task_type='CAUSAL_LM',bias='none'))
    if any(p.requires_grad and 'lora_' not in n for n,p in model.named_parameters()):
        raise ValueError('A base parameter is unexpectedly trainable.')
    before={n:p.detach().cpu().clone() for n,p in model.named_parameters() if p.requires_grad}
    frozen_name,frozen_parameter=next((n,p) for n,p in model.named_parameters() if 'q_proj.base_layer.weight' in n)
    frozen_before=frozen_parameter.detach().cpu().clone()
    arguments=SFTConfig(output_dir=str(output),max_steps=steps,per_device_train_batch_size=1 if smoke else config['batch_size'],
        per_device_eval_batch_size=1,gradient_accumulation_steps=1 if smoke else config['gradient_accumulation_steps'],
        learning_rate=config['learning_rate'],lr_scheduler_type=config['lr_scheduler_type'],warmup_steps=max(1,int(steps*config['warmup_ratio'])),optim='adamw_torch',
        logging_steps=1,eval_strategy='steps',eval_steps=1 if smoke else config['eval_steps'],save_strategy='steps',
        save_steps=1 if smoke else config['save_steps'],save_total_limit=2,seed=config['seed'],data_seed=config['seed'],
        report_to='none',push_to_hub=False,fp16=not smoke and not torch.cuda.is_bf16_supported(),
        bf16=not smoke and torch.cuda.is_bf16_supported(),use_cpu=smoke,gradient_checkpointing=False if smoke else config['gradient_checkpointing'],
        dataset_kwargs={'skip_prepare_dataset':True},max_length=None,packing=False,completion_only_loss=False,
        remove_unused_columns=False,dataloader_num_workers=0,disable_tqdm=True)
    trainer=SFTTrainer(model=model,args=arguments,train_dataset=Dataset.from_list(training),eval_dataset=Dataset.from_list(validation),
        processing_class=tokenizer,data_collator=ResponseCollator(tokenizer.pad_token_id))
    run.update(status='training',train_examples=len(training),validation_examples=len(validation),excluded=excluded,
        effective_training_steps=steps,effective_batch_size=1 if smoke else config['batch_size']*config['gradient_accumulation_steps'],
        base_checkpoint=str(base_path) if not smoke else None,base_revision=config['revision'] if not smoke else None,
        tokenizer_signature=sha((tokenizer_path/'provenance.json').read_bytes()),
        sft_signature=sha((Path(sft_directory)/'manifest.json').read_bytes()) if not smoke else None,
        trainable_parameters=sum(p.numel() for p in model.parameters() if p.requires_grad),
        total_parameters=sum(p.numel() for p in model.parameters()),versions={**run['versions'],**{n:version(n) for n in ('peft','trl')}},
        implementation_sha256=sha(Path(__file__).read_bytes()),resume_from_checkpoint=str(resume) if resume else None)
    write_json(output/'run.json',run)
    started=time.perf_counter()
    if torch.cuda.is_available(): torch.cuda.reset_peak_memory_stats()
    try:
        history=trainer.train(resume_from_checkpoint=str(resume) if resume else None)
        evaluation=trainer.evaluate()
        model.save_pretrained(output/'adapter',safe_serialization=True)
        tokenizer.save_pretrained(output/'adapter')
        changed=any(not torch.equal(before[n],p.detach().cpu()) for n,p in model.named_parameters() if n in before)
        frozen_unchanged=torch.equal(frozen_before,frozen_parameter.detach().cpu())
        if not changed or not frozen_unchanged: raise RuntimeError('Adapter did not change or a frozen base parameter changed.')
        run.update(status='synthetic_smoke_passed' if smoke else 'trained_adapter_not_promoted',gradient_training_occurred=True,
            examples_processed=int(round(trainer.state.epoch*len(training))),examples_processed_scope='Includes repeated epochs; epoch-derived count for single-device training.',
            trainable_parameters_changed=changed,sampled_base_parameter_unchanged=frozen_unchanged,
            training_metrics=history.metrics,validation_loss=evaluation.get('eval_loss'),
            global_step=trainer.state.global_step,educational_accuracy_measured=False,
            adapter_sha256=sha((output/'adapter/adapter_model.safetensors').read_bytes()),
            interpretation='Random tiny Qwen architecture and synthetic repeat-token fixtures; mechanism test only, not pretrained Qwen fine-tuning.' if smoke else 'Source-reference SFT; independent educational evaluation and manual approval still required.')
    except (torch.OutOfMemoryError,MemoryError) as exc:
        run.update(status='out_of_memory',reason=str(exc),gradient_training_occurred=trainer.state.global_step>0)
        if torch.cuda.is_available(): torch.cuda.empty_cache()
    except Exception as exc:
        run.update(status='failed',reason=str(exc),gradient_training_occurred=trainer.state.global_step>0)
        raise
    finally:
        run.update(training_seconds=time.perf_counter()-started,
            gpu_name=torch.cuda.get_device_name() if torch.cuda.is_available() else None,
            peak_cuda_reserved_bytes=torch.cuda.max_memory_reserved() if torch.cuda.is_available() else 0,
            peak_cuda_allocated_bytes=torch.cuda.max_memory_allocated() if torch.cuda.is_available() else 0)
        write_json(output/'run.json',run);write_json(output/'training_logs.json',trainer.state.log_history)
    print(json.dumps(run,indent=2),flush=True)
    return run


def train(config_path,output,tokenizer_path,**kwargs):
    """Record setup/OOM failures as well as errors during optimizer steps."""
    output=within(output)
    if output.exists() and not kwargs.get('resume'):
        raise ValueError('Use a new candidate directory; no checkpoint overwrites.')
    try:
        return _train(config_path,output,tokenizer_path,**kwargs)
    except Exception as exc:
        path=output/'run.json'
        if path.is_file():
            run=json.loads(path.read_text(encoding='utf-8'))
            if run['status'] in ('preflight','training'):
                run.update(status='out_of_memory' if isinstance(exc,MemoryError) or type(exc).__name__=='OutOfMemoryError' else 'failed',
                           reason=str(exc),failure_stage='setup_or_training')
                write_json(path,run)
        raise


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('action',choices=['export','train','smoke'])
    p.add_argument('--prepared');p.add_argument('--output',required=True)
    p.add_argument('--config',default=str(WORK/'qwen_lora_config.json'))
    p.add_argument('--tokenizer',default=str(WORK/'tokenizers/qwen2_5_1_5b'))
    p.add_argument('--sft-directory');p.add_argument('--base-path');p.add_argument('--resume')
    a=p.parse_args()
    if a.action=='export': export_sft(a.prepared,a.output)
    else: train(a.config,a.output,a.tokenizer,sft_directory=a.sft_directory,base_path=a.base_path,smoke=a.action=='smoke',resume=a.resume)
