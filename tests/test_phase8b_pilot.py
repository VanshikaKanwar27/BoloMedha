"""Synthetic portable-bundle safety checks; no model optimization or downloads."""
import json
from pathlib import Path
import pytest
from educational_training import gpu_pilot,sft
from educational_training.rights import sha,MODEL_REVISIONS
from educational_training.pilot_evaluation import numeric_final


@pytest.mark.parametrize('text,expected',[
    ('Final answer: 1,200','1200'),('#### 0.5','1/2'),('Final answer: -3','-3'),
    ('Final answer: $12$','12'),('The calculation used 7 and 12.',None),
    ('Final answer: maybe 12 or 14',None),('Final answer: 1/0',None)])
def test_numeric_scoring_requires_an_explicit_unambiguous_final(text,expected):
    assert numeric_final(text)==expected


class Tokenizer:
    def apply_chat_template(self,messages,**kwargs):
        assert kwargs['return_dict'] is False
        return [1,2] if len(messages)==2 else [1,2,3,4]


@pytest.fixture
def bundle(tmp_path):
    files={}
    for split in ('train','validation'):
        rows=[]
        for i in range(10):
            rows.append(dict(question_id=f'gsm8k:train:{i+(0 if split=="train" else 10)}',split=split,source='gsm8k',
                subject='Mathematics',license='MIT',answer_verification='publisher_human_reference_arithmetic_annotations_checked',
                question_family_id=split+str(i),messages=[dict(role='system',content='Synthetic unit fixture'),
                dict(role='user',content=f'Synthetic {split} puzzle word {chr(97+i)}'),
                dict(role='assistant',content='Add <<8+4=12>>12. Final answer: 12')]))
        p=tmp_path/(split+'.jsonl');p.write_text(''.join(json.dumps(r)+'\n' for r in rows))
        files[p.name]=sha(p.read_bytes())
    p=tmp_path/'LICENSE.gsm8k.txt';p.write_text('Copyright (c) 2021 OpenAI - synthetic metadata fixture')
    files[p.name]=sha(p.read_bytes())
    meta=dict(format=gpu_pilot.FORMAT,base_model='Qwen/Qwen2.5-1.5B-Instruct',
        revision=MODEL_REVISIONS['Qwen/Qwen2.5-1.5B-Instruct'],max_length=512,files=files,
        pilot_counts={'train':10,'validation':10},source={'license':'MIT','publisher':'OpenAI'})
    (tmp_path/'manifest.json').write_text(json.dumps(meta))
    return tmp_path


def digest(bundle): return sha((bundle/'manifest.json').read_bytes())


def change(bundle,field,value):
    p=bundle/'train.jsonl';rows=[json.loads(line) for line in p.read_text().splitlines()]
    rows[0][field]=value;p.write_text(''.join(json.dumps(r)+'\n' for r in rows))
    meta=json.loads((bundle/'manifest.json').read_text());meta['files'][p.name]=sha(p.read_bytes())
    (bundle/'manifest.json').write_text(json.dumps(meta))


def test_relocated_bundle_loads_without_private_windows_release(bundle,monkeypatch):
    monkeypatch.setattr(sft,'load_prepared',lambda *_:pytest.fail('Portable data must not read the private release.'))
    data,_=sft.load_sft_data(bundle,Tokenizer(),512,digest(bundle))
    assert len(data['train'])==10 and all(x==-100 for x in data['train'][0]['labels'][:2])


@pytest.mark.parametrize('fingerprint',[None,'wrong'])
def test_explicit_approved_fingerprint_is_required(bundle,fingerprint):
    with pytest.raises(ValueError,match='fingerprint'):gpu_pilot.load_portable(bundle,Tokenizer(),512,fingerprint)


@pytest.mark.parametrize('field,value',[
    ('question_id','gsm8k:test:0'),('split','test'),('source','private_data'),
    ('subject','Physics'),('license','unknown'),('answer_verification','AI_generated'),
    ('question_id','gsm8k:train:1')])
def test_ineligible_and_reserved_examples_rejected(bundle,field,value):
    change(bundle,field,value)
    with pytest.raises(ValueError):gpu_pilot.load_portable(bundle,Tokenizer(),512,digest(bundle))


def test_family_crossing_splits_is_rejected(bundle):
    change(bundle,'question_family_id','validation0')
    with pytest.raises(ValueError,match='family'):gpu_pilot.load_portable(bundle,Tokenizer(),512,digest(bundle))


def test_tampered_data_cannot_use_old_manifest(bundle):
    (bundle/'train.jsonl').write_text('changed')
    with pytest.raises(ValueError,match='changed'):gpu_pilot.load_portable(bundle,Tokenizer(),512,digest(bundle))


def test_test_files_are_never_accepted_in_portable_inventory(bundle):
    m=json.loads((bundle/'manifest.json').read_text());m['files']['test.jsonl']='forbidden'
    (bundle/'manifest.json').write_text(json.dumps(m))
    with pytest.raises(ValueError):gpu_pilot.load_portable(bundle,Tokenizer(),512,digest(bundle))


def test_large_weights_not_downloaded_without_approval():
    with pytest.raises(ValueError,match='approval'):gpu_pilot.acquire_base('unused')


def test_no_gpu_does_not_download_weights_even_when_flag_given(monkeypatch):
    monkeypatch.setattr(gpu_pilot,'hardware',lambda:{'cuda_available':False})
    with pytest.raises(ValueError,match='CUDA'):gpu_pilot.acquire_base('unused',True)
