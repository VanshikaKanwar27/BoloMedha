"""One bounded raw-classifier baseline on the frozen new-source diagnostic."""
import argparse
import json
from pathlib import Path
import time

from .classifiers import metrics
from .ingestion import load_prepared
from .rights import sha, within, write_json


def compare_active(prepared, experiment, output):
    import torch
    from classification import load_models
    import psutil
    rows,manifest=load_prepared(prepared)
    experiment=within(experiment);output=within(output)
    if output.exists(): raise ValueError('Baseline already recorded; do not repeatedly evaluate this holdout.')
    protocol=json.loads((experiment/'frozen_protocol.json').read_text(encoding='utf-8'))
    lookup={r['question_id']:r for r in rows};test=[lookup[key] for key in protocol['test_ids']]
    if any(r['split']!='test' or r['quality_flags'] for r in test): raise ValueError('Invalid frozen test examples.')
    torch.set_num_threads(4)
    started=time.perf_counter();bundle=load_models();loading=time.perf_counter()-started
    predictions=[];started=time.perf_counter()
    for start in range(0,len(test),8):
        batch=bundle.tokenizer([r['question'] for r in test[start:start+8]],return_tensors='pt',padding=True,truncation=True,max_length=256)
        with torch.inference_mode(): indices=bundle.subject(**batch).logits.argmax(dim=-1).tolist()
        predictions.extend(bundle.subject.config.id2label[i] for i in indices)
    seconds=time.perf_counter()-started
    labels=sorted(bundle.subject.config.id2label.values())
    observed=sorted({r['subject'] for r in test})
    result=dict(model='Existing DistilBERT, raw subject checkpoint; no Qwen routing',
        dataset_sha256=manifest['records_sha256'],protocol_sha256=sha((experiment/'frozen_protocol.json').read_bytes()),
        evaluation_support=observed,full_output_space_metrics=metrics([r['subject'] for r in test],predictions,labels),
        observed_subject_macro_metrics=metrics([r['subject'] for r in test],predictions,observed),
        checkpoint_load_seconds=loading,inference_seconds=seconds,mean_inference_ms=seconds*1000/len(test),
        rss_after_bytes=psutil.Process().memory_info().rss,
        predictions=[dict(id=r['question_id'],expected=r['subject'],predicted=p) for r,p in zip(test,predictions)],
        qualification='Only Mathematics/Computer Science public-source diagnostic. Candidate has two outputs; active model has five. Not a fair full-task promotion comparison, no educator gold or source-independent evaluation.',
        historical_baseline='91.91% historical source-label agreement is a different dataset/protocol and is not compared numerically as an improvement.')
    output.parent.mkdir(parents=True,exist_ok=True);write_json(output,result)
    print(json.dumps({k:v for k,v in result.items() if k!='predictions'},indent=2),flush=True)
    return result


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--prepared',required=True)
    p.add_argument('--experiment',required=True);p.add_argument('--output',required=True);a=p.parse_args()
    compare_active(a.prepared,a.experiment,a.output)
