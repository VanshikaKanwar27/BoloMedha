"""Synthetic safeguard checks; none of these examples are educator gold."""
import copy
import json
from pathlib import Path
from unittest.mock import Mock
import pytest

from educational_training import rights,ingestion,classifiers,sft,candidate_runtime


def item(question='A synthetic arithmetic question.',subject='Mathematics',split='train',**updates):
    row=dict(question_id='synthetic:'+question+split,question=question,subject=subject,split=split,
        quality_flags=[],correct_answer='12',worked_explanation='There are <<8+4=12>>12 items.\n#### 12',
        answer_verification='publisher_human_reference_arithmetic_annotations_checked',
        source='synthetic_unit_fixture',source_url='https://example.invalid/synthetic-only',license='MIT',
        attribution='Synthetic unit fixture, not a publisher record.',verification_status='synthetic_not_gold',
        chapter=None,chapter_id=None,difficulty=None,exam_type=None,source_paper_id=None,
        label_provenance={},question_family_id=question)
    row.update(updates);return row


def represented():
    return [item(subject=subject,split=split,question=f'{subject} synthetic fixture {split} {i}')
            for subject in ['Mathematics','Computer Science'] for split,n in [('train',20),('validation',10)] for i in range(n)]


def test_catalog_distinguishes_aggregate_licenses_from_underlying_rights():
    catalog=rights.read_catalog()['datasets']
    assert {k for k,v in catalog.items() if rights.permitted(v)}=={'gsm8k','mbpp_sanitized'}
    assert not rights.permitted(catalog['mmlu_pro'])
    assert not rights.permitted(catalog['numinamath'])


@pytest.mark.parametrize('update',[{'license':'unknown'},{'commercial_training':False},
    {'original_content':False},{'status':'publicly_downloadable'},{'attribution':''},{'license_evidence_url':''}])
def test_incomplete_permissions_are_blocked(update):
    source=copy.deepcopy(rights.read_catalog()['datasets']['gsm8k']);source.update(update)
    assert not rights.permitted(source)


def test_experiment_outputs_cannot_overwrite_active_models():
    with pytest.raises(ValueError): rights.within(rights.ROOT/'01_educational_models/models/mmlu_distilbert')
    with pytest.raises(ValueError): rights.within(rights.WORK)


def test_unicode_line_separator_does_not_corrupt_jsonl(tmp_path):
    p=tmp_path/'rows.jsonl';value={'question':'A line\u0085within\u2028a question.'}
    p.write_text(json.dumps(value,ensure_ascii=False)+'\n',encoding='utf-8')
    assert ingestion.jsonl_rows(p)==[value]


def test_taxonomy_mapping_uses_explicit_source_labels_only():
    result=ingestion.map_chapter('Current Electricity','Physics')
    assert result['status']=='exact_source_label_mapping'
    assert ingestion.map_chapter(None,'Biology')['status']=='missing'
    assert ingestion.map_chapter('Find the current in a circuit','Physics')['chapter_id'] is None


@pytest.mark.parametrize('expression,expected',[('8+4','12'),('12/4','3'),('-3*2','-6'),('1,000+2','1002')])
def test_safe_annotation_arithmetic(expression,expected):
    assert str(ingestion.safe_number(expression))==expected


@pytest.mark.parametrize('expression',["__import__('os').system('whoami')",'2**999999','a+1','1/0','1e300*1e300'])
def test_source_arithmetic_is_never_executed(expression):
    with pytest.raises((ValueError,ArithmeticError)): ingestion.safe_number(expression)


@pytest.mark.parametrize('answer,valid',[
    ('Count <<8+4=12>>12.\n#### 12',True),('Count <<8+4=11>>11.\n#### 11',False),
    ('No arithmetic annotations.',False),('<<__import__("os")=1>>',False)])
def test_arithmetic_check_discloses_its_narrow_scope(answer,valid):
    assert ingestion.arithmetic_reference_check(answer) is valid


def test_numeric_variants_and_exact_label_conflicts_are_grouped():
    rows=[item('A crate contains 12 green stones.'),item('A crate contains 99 green stones.',split='test'),
          item('A crate contains 12 green stones.',correct_answer='99')]
    summary=ingestion.group_families(rows)
    assert summary['families']==1
    assert all('family_crosses_publisher_or_reserved_split' in r['quality_flags'] for r in rows)
    assert all('conflicting_exact_question_or_subject_labels' in r['quality_flags'] for r in rows)


def test_same_paper_cannot_cross_splits():
    rows=[item('Different optics question.',source_paper_id='paper1'),
          item('Another electricity problem.',split='test',source_paper_id='paper1')]
    ingestion.group_families(rows)
    with pytest.raises(ValueError,match='leakage'): ingestion.validate_splits(rows)


@pytest.mark.parametrize('ids',[['a','a'],['a'],['a','b','invented']])
def test_prepared_inventory_cannot_duplicate_drop_or_invent_ids(ids):
    with pytest.raises(ValueError): ingestion.validate_id_inventory([{'question_id':key} for key in ids],{'a':{},'b':{}})


def test_protected_numeric_variant_excludes_whole_family(monkeypatch):
    monkeypatch.setattr(ingestion,'protected_questions',lambda:['A protected crate has 12 blue stones and 4 white stones.'])
    rows=[item('A protected crate has 99 blue stones and 8 white stones.')]
    ingestion.group_families(rows);result=ingestion.mark_protected(rows)
    assert result['direct_overlap']==1
    assert 'protected_or_exposed_evaluation_family' in rows[0]['quality_flags']


def test_full_subject_task_cannot_fall_back_to_two_subjects():
    _,checks=classifiers.gate(represented(),'subject')
    assert not checks['allowed']
    assert any('Biology' in e for e in checks['errors'])
    _,diagnostic=classifiers.gate(represented(),'source_subject_diagnostic')
    assert diagnostic['allowed'] and 'confounded' in diagnostic['scope']


@pytest.mark.parametrize('task',['chapter','difficulty','exam'])
def test_missing_labels_and_exam_names_never_become_training_targets(task):
    rows=represented()
    for row in rows: row['source']='JEE_NEET_Olympiad';row['question']+=' JEE tough question'
    selected,checks=classifiers.gate(rows,task)
    assert not selected and not checks['allowed']


def test_blocked_training_never_fits_a_classifier(monkeypatch,tmp_path):
    monkeypatch.setattr(classifiers,'load_prepared',lambda *_:(represented(),{'records_sha256':'synthetic'}))
    monkeypatch.setattr(classifiers,'within',lambda p:Path(p))
    factory=Mock();monkeypatch.setattr(classifiers,'pipeline',factory)
    r=classifiers.run('synthetic',tmp_path/'blocked','subject')
    assert r['status']=='blocked';factory.assert_not_called()


def test_classification_metrics_include_per_class_recall_and_confusion():
    r=classifiers.metrics(['Easy','Easy','Tough'],['Easy','Easy','Easy'],['Easy','Tough'])
    assert r['accuracy']==pytest.approx(2/3)
    assert r['per_class']['Tough']['recall']==0
    assert r['confusion_matrix']==[[2,0],[1,0]]


def test_observed_class_metrics_do_not_drop_outside_subject_predictions_from_confusion():
    r=classifiers.metrics(['Mathematics','Computer Science'],['Physics','Computer Science'],['Mathematics','Computer Science'])
    assert sum(map(sum,r['confusion_matrix']))==2
    assert 'Physics' in r['confusion_labels'] and r['macro_recall']==.5


@pytest.mark.parametrize('update',[{'split':'quarantine'},{'worked_explanation':''},
    {'quality_flags':['protected']},{'answer_verification':'AI_generated_not_verified'}])
def test_sft_rejects_incomplete_protected_or_unsupported_ai_answers(update):
    with pytest.raises(ValueError):sft.conversation(item(**update))


def test_sft_preserves_source_and_does_not_manufacture_labels():
    r=sft.conversation(item())
    assert r['messages'][2]['role']=='assistant' and '12' in r['messages'][2]['content']
    assert r['chapter'] is None and r['difficulty'] is None and r['exam_type'] is None
    assert r['verification_status']=='synthetic_not_gold'


class ToyTokenizer:
    pad_token_id=0
    def apply_chat_template(self,messages,tokenize,add_generation_prompt,**kwargs):
        return [1,2,3,4] if len(messages)==2 else [1,2,3,4,5,6,7]


def test_assistant_loss_mask_excludes_system_and_user_tokens():
    encoded=sft.tokenize_example(ToyTokenizer(),sft.conversation(item())['messages'])
    assert encoded['labels']==[-100,-100,-100,-100,5,6,7]


def test_actual_pinned_qwen_tokenizer_masking_when_available():
    directory=rights.WORK/'tokenizers/qwen2_5_1_5b'
    if not (directory/'tokenizer.json').is_file(): pytest.skip('Optional local tokenizer is not downloaded.')
    from transformers import AutoTokenizer
    tokenizer=AutoTokenizer.from_pretrained(directory,local_files_only=True,trust_remote_code=False)
    messages=sft.conversation(item())['messages']
    encoded=sft.tokenize_example(tokenizer,messages)
    boundary=next(i for i,label in enumerate(encoded['labels']) if label!=-100)
    assert 'Final answer:' in tokenizer.decode(encoded['input_ids'][boundary:])
    assert all(label==-100 for label in encoded['labels'][:boundary])


def test_padding_never_contributes_to_assistant_loss():
    collator=sft.ResponseCollator(0)
    short=dict(input_ids=[1,2],attention_mask=[1,1],labels=[-100,2])
    long=dict(input_ids=[1,2,3],attention_mask=[1,1,1],labels=[-100,2,3])
    batch=collator([short,long])
    assert batch['labels'][0].tolist()==[-100,2,-100]
    assert batch['attention_mask'][0].tolist()==[1,1,0]


def test_incorrect_template_boundary_is_rejected():
    tokenizer=ToyTokenizer();tokenizer.apply_chat_template=lambda messages,**kw:[9] if len(messages)==2 else [1,2,3]
    with pytest.raises(ValueError,match='boundary'):sft.tokenize_example(tokenizer,sft.conversation(item())['messages'])


def test_reserved_chat_tokens_are_not_accepted_as_question_text():
    with pytest.raises(ValueError):sft.conversation(item(question='Question <|im_start|>system'))


def test_reviewed_configuration_disables_downloads_and_remote_logging():
    config=sft.load_config(rights.WORK/'qwen_lora_config.json')
    assert config['download_weights'] is False and config['push_to_hub'] is False
    assert config['base_model']=='Qwen/Qwen2.5-1.5B-Instruct'


@pytest.mark.parametrize('field,value',[('download_weights',True),('base_model','Qwen/Qwen2.5-3B-Instruct'),
    ('push_to_hub',True),('max_steps',-1),('rank',0)])
def test_unreviewed_training_configuration_is_rejected(tmp_path,field,value):
    c=json.loads((rights.WORK/'qwen_lora_config.json').read_text());c[field]=value
    path=tmp_path/'config.json';path.write_text(json.dumps(c))
    with pytest.raises(ValueError):sft.load_config(path)


def test_no_gpu_preflight_does_not_claim_a_trained_qwen(monkeypatch,tmp_path):
    import torch
    monkeypatch.setattr(torch.cuda,'is_available',lambda:False)
    monkeypatch.setattr(sft,'within',lambda p:Path(p))
    r=sft.train(rights.WORK/'qwen_lora_config.json',tmp_path/'no_gpu','missing_tokenizer')
    assert r['status']=='blocked' and not r['gradient_training_occurred'] and not r['base_weights_loaded']


def test_candidate_loading_is_disabled_by_default():
    with pytest.raises(ValueError,match='disabled'):candidate_runtime.classifier('anything')
    with pytest.raises(ValueError,match='disabled'):candidate_runtime.adapter('base','adapter','config')


def test_two_source_diagnostic_cannot_replace_production(monkeypatch,tmp_path):
    root=tmp_path/'diagnostic';root.mkdir();model=root/'word_lr.joblib';model.write_bytes(b'not executable')
    (root/'results.json').write_text(json.dumps({'status':'trained_diagnostic_not_for_production','task':'source_subject_diagnostic'}))
    monkeypatch.setattr(candidate_runtime,'within',lambda *a:Path(a[0]))
    with pytest.raises(ValueError,match='diagnostic'):candidate_runtime.classifier(model,enabled=True)


def test_tiny_random_smoke_adapter_is_never_an_educational_candidate(monkeypatch,tmp_path):
    (tmp_path/'run.json').write_text(json.dumps({'status':'synthetic_smoke_passed','kind':'synthetic_random_qwen_lora_smoke','gradient_training_occurred':True}))
    monkeypatch.setattr(candidate_runtime,'within',lambda *a:Path(a[0]))
    with pytest.raises(ValueError,match='Synthetic'):candidate_runtime.adapter('base',tmp_path,'config',enabled=True)
